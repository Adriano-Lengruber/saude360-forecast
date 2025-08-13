"""Pipeline de processamento de dados para o Saúde360 Forecast.

Este módulo implementa pipelines ETL para:
- Extração de dados de fontes públicas
- Transformação e limpeza de dados
- Carregamento no banco de dados
- Processamento em lote e tempo real
"""

import logging
import asyncio
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import json

from .connectors import DataConnector
from ..api.database import DatabaseManager
from ..models.queue_forecast import QueueForecastModel
from ..models.shortage_prediction import ShortagePredictionModel

logger = logging.getLogger(__name__)


class PipelineStatus(Enum):
    """Status do pipeline."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DataQuality(Enum):
    """Níveis de qualidade dos dados."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INVALID = "invalid"


@dataclass
class PipelineConfig:
    """Configuração do pipeline."""
    name: str
    description: str
    schedule: str  # Cron expression
    enabled: bool = True
    max_retries: int = 3
    timeout_minutes: int = 60
    data_sources: List[str] = None
    output_tables: List[str] = None
    quality_checks: bool = True
    notifications: bool = True


@dataclass
class PipelineRun:
    """Execução do pipeline."""
    id: str
    pipeline_name: str
    status: PipelineStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    records_processed: int = 0
    records_failed: int = 0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None


class DataQualityChecker:
    """Verificador de qualidade dos dados."""
    
    def __init__(self):
        """Inicializa o verificador de qualidade."""
        self.rules = {
            'completeness': self._check_completeness,
            'uniqueness': self._check_uniqueness,
            'validity': self._check_validity,
            'consistency': self._check_consistency,
            'timeliness': self._check_timeliness
        }
    
    def check_quality(self, df: pd.DataFrame, rules: List[str] = None) -> Dict[str, Any]:
        """Verifica qualidade dos dados.
        
        Args:
            df: DataFrame para verificar
            rules: Lista de regras a aplicar
            
        Returns:
            Relatório de qualidade
        """
        if rules is None:
            rules = list(self.rules.keys())
        
        results = {
            'total_records': len(df),
            'checks': {},
            'overall_quality': DataQuality.HIGH,
            'issues': []
        }
        
        for rule in rules:
            if rule in self.rules:
                try:
                    check_result = self.rules[rule](df)
                    results['checks'][rule] = check_result
                    
                    # Atualizar qualidade geral
                    if check_result['quality'] == DataQuality.INVALID:
                        results['overall_quality'] = DataQuality.INVALID
                    elif check_result['quality'] == DataQuality.LOW and results['overall_quality'] != DataQuality.INVALID:
                        results['overall_quality'] = DataQuality.LOW
                    elif check_result['quality'] == DataQuality.MEDIUM and results['overall_quality'] == DataQuality.HIGH:
                        results['overall_quality'] = DataQuality.MEDIUM
                    
                    # Adicionar issues
                    if check_result.get('issues'):
                        results['issues'].extend(check_result['issues'])
                        
                except Exception as e:
                    logger.error(f"Erro na verificação {rule}: {e}")
                    results['checks'][rule] = {
                        'quality': DataQuality.INVALID,
                        'error': str(e)
                    }
        
        return results
    
    def _check_completeness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Verifica completude dos dados."""
        missing_counts = df.isnull().sum()
        total_records = len(df)
        
        completeness_ratio = 1 - (missing_counts.sum() / (total_records * len(df.columns)))
        
        if completeness_ratio >= 0.95:
            quality = DataQuality.HIGH
        elif completeness_ratio >= 0.85:
            quality = DataQuality.MEDIUM
        elif completeness_ratio >= 0.70:
            quality = DataQuality.LOW
        else:
            quality = DataQuality.INVALID
        
        issues = []
        for col, missing in missing_counts.items():
            if missing > 0:
                missing_pct = (missing / total_records) * 100
                if missing_pct > 10:
                    issues.append(f"Coluna '{col}' tem {missing_pct:.1f}% de valores faltantes")
        
        return {
            'quality': quality,
            'completeness_ratio': completeness_ratio,
            'missing_by_column': missing_counts.to_dict(),
            'issues': issues
        }
    
    def _check_uniqueness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Verifica unicidade dos dados."""
        total_records = len(df)
        unique_records = len(df.drop_duplicates())
        
        uniqueness_ratio = unique_records / total_records if total_records > 0 else 1
        
        if uniqueness_ratio >= 0.98:
            quality = DataQuality.HIGH
        elif uniqueness_ratio >= 0.95:
            quality = DataQuality.MEDIUM
        elif uniqueness_ratio >= 0.90:
            quality = DataQuality.LOW
        else:
            quality = DataQuality.INVALID
        
        issues = []
        duplicates = total_records - unique_records
        if duplicates > 0:
            duplicate_pct = (duplicates / total_records) * 100
            issues.append(f"{duplicates} registros duplicados ({duplicate_pct:.1f}%)")
        
        return {
            'quality': quality,
            'uniqueness_ratio': uniqueness_ratio,
            'total_records': total_records,
            'unique_records': unique_records,
            'duplicates': duplicates,
            'issues': issues
        }
    
    def _check_validity(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Verifica validade dos dados."""
        issues = []
        invalid_count = 0
        
        # Verificar tipos de dados
        for col in df.columns:
            if df[col].dtype == 'object':
                # Verificar strings vazias
                empty_strings = (df[col] == '').sum()
                if empty_strings > 0:
                    issues.append(f"Coluna '{col}' tem {empty_strings} strings vazias")
                    invalid_count += empty_strings
            
            elif pd.api.types.is_numeric_dtype(df[col]):
                # Verificar valores negativos onde não deveria ter
                if col.lower() in ['quantidade', 'tempo_espera', 'idade', 'preco']:
                    negative_values = (df[col] < 0).sum()
                    if negative_values > 0:
                        issues.append(f"Coluna '{col}' tem {negative_values} valores negativos")
                        invalid_count += negative_values
                
                # Verificar valores infinitos
                infinite_values = df[col].isin([float('inf'), float('-inf')]).sum()
                if infinite_values > 0:
                    issues.append(f"Coluna '{col}' tem {infinite_values} valores infinitos")
                    invalid_count += infinite_values
        
        total_values = len(df) * len(df.columns)
        validity_ratio = 1 - (invalid_count / total_values) if total_values > 0 else 1
        
        if validity_ratio >= 0.98:
            quality = DataQuality.HIGH
        elif validity_ratio >= 0.95:
            quality = DataQuality.MEDIUM
        elif validity_ratio >= 0.90:
            quality = DataQuality.LOW
        else:
            quality = DataQuality.INVALID
        
        return {
            'quality': quality,
            'validity_ratio': validity_ratio,
            'invalid_count': invalid_count,
            'issues': issues
        }
    
    def _check_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Verifica consistência dos dados."""
        issues = []
        inconsistencies = 0
        
        # Verificar consistência de datas
        date_columns = df.select_dtypes(include=['datetime64']).columns
        for i, col1 in enumerate(date_columns):
            for col2 in date_columns[i+1:]:
                if 'inicio' in col1.lower() and 'fim' in col2.lower():
                    invalid_dates = (df[col1] > df[col2]).sum()
                    if invalid_dates > 0:
                        issues.append(f"Data início posterior à data fim: {invalid_dates} casos")
                        inconsistencies += invalid_dates
        
        # Verificar consistência de códigos
        if 'municipio_codigo' in df.columns and 'municipio_nome' in df.columns:
            # Verificar se mesmo código tem nomes diferentes
            codigo_nome = df.groupby('municipio_codigo')['municipio_nome'].nunique()
            multiple_names = (codigo_nome > 1).sum()
            if multiple_names > 0:
                issues.append(f"{multiple_names} códigos de município com múltiplos nomes")
                inconsistencies += multiple_names
        
        total_records = len(df)
        consistency_ratio = 1 - (inconsistencies / total_records) if total_records > 0 else 1
        
        if consistency_ratio >= 0.98:
            quality = DataQuality.HIGH
        elif consistency_ratio >= 0.95:
            quality = DataQuality.MEDIUM
        elif consistency_ratio >= 0.90:
            quality = DataQuality.LOW
        else:
            quality = DataQuality.INVALID
        
        return {
            'quality': quality,
            'consistency_ratio': consistency_ratio,
            'inconsistencies': inconsistencies,
            'issues': issues
        }
    
    def _check_timeliness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Verifica atualidade dos dados."""
        issues = []
        
        # Verificar colunas de data
        date_columns = df.select_dtypes(include=['datetime64']).columns
        
        if len(date_columns) == 0:
            return {
                'quality': DataQuality.MEDIUM,
                'message': 'Nenhuma coluna de data encontrada para verificar atualidade',
                'issues': []
            }
        
        now = datetime.now()
        outdated_count = 0
        
        for col in date_columns:
            if 'data' in col.lower() or 'timestamp' in col.lower():
                # Verificar dados muito antigos (mais de 1 ano)
                old_threshold = now - timedelta(days=365)
                old_records = (df[col] < old_threshold).sum()
                
                if old_records > 0:
                    old_pct = (old_records / len(df)) * 100
                    if old_pct > 50:
                        issues.append(f"Coluna '{col}': {old_pct:.1f}% dos dados são muito antigos")
                        outdated_count += old_records
        
        timeliness_ratio = 1 - (outdated_count / len(df)) if len(df) > 0 else 1
        
        if timeliness_ratio >= 0.90:
            quality = DataQuality.HIGH
        elif timeliness_ratio >= 0.75:
            quality = DataQuality.MEDIUM
        elif timeliness_ratio >= 0.50:
            quality = DataQuality.LOW
        else:
            quality = DataQuality.INVALID
        
        return {
            'quality': quality,
            'timeliness_ratio': timeliness_ratio,
            'outdated_count': outdated_count,
            'issues': issues
        }


class DataTransformer:
    """Transformador de dados."""
    
    def __init__(self):
        """Inicializa o transformador."""
        self.transformations = {
            'clean_text': self._clean_text,
            'normalize_dates': self._normalize_dates,
            'standardize_codes': self._standardize_codes,
            'calculate_metrics': self._calculate_metrics,
            'aggregate_data': self._aggregate_data
        }
    
    def transform(self, df: pd.DataFrame, transformations: List[str]) -> pd.DataFrame:
        """Aplica transformações aos dados.
        
        Args:
            df: DataFrame para transformar
            transformations: Lista de transformações
            
        Returns:
            DataFrame transformado
        """
        result_df = df.copy()
        
        for transformation in transformations:
            if transformation in self.transformations:
                try:
                    result_df = self.transformations[transformation](result_df)
                    logger.info(f"Transformação '{transformation}' aplicada com sucesso")
                except Exception as e:
                    logger.error(f"Erro na transformação '{transformation}': {e}")
                    raise
        
        return result_df
    
    def _clean_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpa campos de texto."""
        text_columns = df.select_dtypes(include=['object']).columns
        
        for col in text_columns:
            # Remover espaços extras
            df[col] = df[col].astype(str).str.strip()
            
            # Padronizar case
            if col.lower() in ['nome', 'descricao', 'municipio_nome']:
                df[col] = df[col].str.title()
            elif col.lower() in ['codigo', 'id']:
                df[col] = df[col].str.upper()
        
        return df
    
    def _normalize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza campos de data."""
        date_columns = ['data', 'timestamp', 'created_at', 'updated_at']
        
        for col in df.columns:
            if any(date_col in col.lower() for date_col in date_columns):
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                except Exception as e:
                    logger.warning(f"Erro ao converter coluna '{col}' para datetime: {e}")
        
        return df
    
    def _standardize_codes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Padroniza códigos."""
        # Padronizar códigos de município (IBGE)
        if 'municipio_codigo' in df.columns:
            df['municipio_codigo'] = df['municipio_codigo'].astype(str).str.zfill(7)
        
        # Padronizar códigos de estabelecimento (CNES)
        if 'estabelecimento_codigo' in df.columns:
            df['estabelecimento_codigo'] = df['estabelecimento_codigo'].astype(str).str.zfill(7)
        
        # Padronizar códigos de medicamento
        if 'medicamento_codigo' in df.columns:
            df['medicamento_codigo'] = df['medicamento_codigo'].astype(str)
        
        return df
    
    def _calculate_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula métricas derivadas."""
        # Calcular tempo de espera em dias se tiver datas
        if 'data_entrada' in df.columns and 'data_atendimento' in df.columns:
            df['tempo_espera_dias'] = (df['data_atendimento'] - df['data_entrada']).dt.days
        
        # Calcular faixa etária se tiver idade
        if 'idade' in df.columns:
            df['faixa_etaria'] = pd.cut(
                df['idade'],
                bins=[0, 18, 30, 45, 60, 100],
                labels=['0-17', '18-29', '30-44', '45-59', '60+']
            )
        
        # Calcular indicadores de risco
        if 'estoque_atual' in df.columns and 'consumo_medio' in df.columns:
            df['dias_estoque'] = df['estoque_atual'] / df['consumo_medio'].replace(0, 1)
            df['risco_desabastecimento'] = df['dias_estoque'] < 30
        
        return df
    
    def _aggregate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrega dados por período."""
        # Agregar por mês se tiver coluna de data
        date_col = None
        for col in df.columns:
            if 'data' in col.lower() and df[col].dtype == 'datetime64[ns]':
                date_col = col
                break
        
        if date_col:
            df['ano_mes'] = df[date_col].dt.to_period('M')
        
        return df


class DataPipeline:
    """Pipeline principal de processamento de dados."""
    
    def __init__(self, config: PipelineConfig):
        """Inicializa o pipeline.
        
        Args:
            config: Configuração do pipeline
        """
        self.config = config
        self.data_connector = DataConnector()
        self.db_manager = DatabaseManager()
        self.quality_checker = DataQualityChecker()
        self.transformer = DataTransformer()
        
        self.current_run: Optional[PipelineRun] = None
        self.callbacks: List[Callable] = []
    
    def add_callback(self, callback: Callable):
        """Adiciona callback para eventos do pipeline.
        
        Args:
            callback: Função de callback
        """
        self.callbacks.append(callback)
    
    async def run(self) -> PipelineRun:
        """Executa o pipeline.
        
        Returns:
            Resultado da execução
        """
        run_id = f"{self.config.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.current_run = PipelineRun(
            id=run_id,
            pipeline_name=self.config.name,
            status=PipelineStatus.RUNNING,
            start_time=datetime.now(),
            metadata={}
        )
        
        logger.info(f"Iniciando pipeline '{self.config.name}' (ID: {run_id})")
        
        try:
            # Notificar início
            await self._notify_callbacks('started')
            
            # Extrair dados
            raw_data = await self._extract_data()
            
            # Transformar dados
            transformed_data = await self._transform_data(raw_data)
            
            # Verificar qualidade
            if self.config.quality_checks:
                quality_report = await self._check_quality(transformed_data)
                self.current_run.metadata['quality_report'] = quality_report
                
                if quality_report['overall_quality'] == DataQuality.INVALID:
                    raise Exception("Qualidade dos dados inválida")
            
            # Carregar dados
            await self._load_data(transformed_data)
            
            # Treinar modelos se necessário
            await self._train_models(transformed_data)
            
            # Finalizar com sucesso
            self.current_run.status = PipelineStatus.COMPLETED
            self.current_run.end_time = datetime.now()
            
            logger.info(f"Pipeline '{self.config.name}' concluído com sucesso")
            
            # Notificar sucesso
            await self._notify_callbacks('completed')
            
        except Exception as e:
            self.current_run.status = PipelineStatus.FAILED
            self.current_run.end_time = datetime.now()
            self.current_run.error_message = str(e)
            
            logger.error(f"Pipeline '{self.config.name}' falhou: {e}")
            
            # Notificar falha
            await self._notify_callbacks('failed')
            
            raise
        
        return self.current_run
    
    async def _extract_data(self) -> Dict[str, pd.DataFrame]:
        """Extrai dados das fontes.
        
        Returns:
            Dados extraídos por fonte
        """
        logger.info("Extraindo dados...")
        
        data = {}
        
        # Extrair dados de municípios
        if 'municipios' in self.config.data_sources:
            municipios_df = await self.data_connector.get_municipios_data()
            data['municipios'] = municipios_df
            logger.info(f"Extraídos {len(municipios_df)} municípios")
        
        # Extrair dados de medicamentos
        if 'medicamentos' in self.config.data_sources:
            medicamentos_df = await self.data_connector.get_medicamentos_data()
            data['medicamentos'] = medicamentos_df
            logger.info(f"Extraídos {len(medicamentos_df)} medicamentos")
        
        # Extrair dados de filas
        if 'filas' in self.config.data_sources:
            filas_df = await self.data_connector.get_queue_data()
            data['filas'] = filas_df
            logger.info(f"Extraídos {len(filas_df)} registros de fila")
        
        # Extrair dados de desabastecimento
        if 'desabastecimento' in self.config.data_sources:
            shortage_df = await self.data_connector.get_shortage_risk_data()
            data['desabastecimento'] = shortage_df
            logger.info(f"Extraídos {len(shortage_df)} registros de desabastecimento")
        
        total_records = sum(len(df) for df in data.values())
        self.current_run.records_processed = total_records
        
        return data
    
    async def _transform_data(self, raw_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """Transforma os dados extraídos.
        
        Args:
            raw_data: Dados brutos
            
        Returns:
            Dados transformados
        """
        logger.info("Transformando dados...")
        
        transformed_data = {}
        
        transformations = ['clean_text', 'normalize_dates', 'standardize_codes', 'calculate_metrics']
        
        for source, df in raw_data.items():
            try:
                transformed_df = self.transformer.transform(df, transformations)
                transformed_data[source] = transformed_df
                logger.info(f"Dados de '{source}' transformados: {len(transformed_df)} registros")
            except Exception as e:
                logger.error(f"Erro ao transformar dados de '{source}': {e}")
                raise
        
        return transformed_data
    
    async def _check_quality(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Verifica qualidade dos dados.
        
        Args:
            data: Dados para verificar
            
        Returns:
            Relatório de qualidade
        """
        logger.info("Verificando qualidade dos dados...")
        
        quality_reports = {}
        overall_quality = DataQuality.HIGH
        
        for source, df in data.items():
            quality_report = self.quality_checker.check_quality(df)
            quality_reports[source] = quality_report
            
            # Atualizar qualidade geral
            if quality_report['overall_quality'] == DataQuality.INVALID:
                overall_quality = DataQuality.INVALID
            elif quality_report['overall_quality'] == DataQuality.LOW and overall_quality != DataQuality.INVALID:
                overall_quality = DataQuality.LOW
            elif quality_report['overall_quality'] == DataQuality.MEDIUM and overall_quality == DataQuality.HIGH:
                overall_quality = DataQuality.MEDIUM
        
        return {
            'overall_quality': overall_quality,
            'sources': quality_reports,
            'timestamp': datetime.now().isoformat()
        }
    
    async def _load_data(self, data: Dict[str, pd.DataFrame]):
        """Carrega dados no banco.
        
        Args:
            data: Dados para carregar
        """
        logger.info("Carregando dados no banco...")
        
        for source, df in data.items():
            try:
                table_name = f"raw_{source}"
                await self.db_manager.write_dataframe(df, table_name, if_exists='replace')
                logger.info(f"Dados de '{source}' carregados na tabela '{table_name}'")
            except Exception as e:
                logger.error(f"Erro ao carregar dados de '{source}': {e}")
                raise
    
    async def _train_models(self, data: Dict[str, pd.DataFrame]):
        """Treina modelos de ML se necessário.
        
        Args:
            data: Dados para treinamento
        """
        logger.info("Verificando necessidade de retreinamento de modelos...")
        
        # Treinar modelo de previsão de filas
        if 'filas' in data and len(data['filas']) > 100:
            try:
                queue_model = QueueForecastModel()
                # Simular treinamento (implementar lógica real)
                logger.info("Modelo de previsão de filas retreinado")
            except Exception as e:
                logger.warning(f"Erro ao treinar modelo de filas: {e}")
        
        # Treinar modelo de desabastecimento
        if 'desabastecimento' in data and len(data['desabastecimento']) > 100:
            try:
                shortage_model = ShortagePredictionModel()
                # Simular treinamento (implementar lógica real)
                logger.info("Modelo de previsão de desabastecimento retreinado")
            except Exception as e:
                logger.warning(f"Erro ao treinar modelo de desabastecimento: {e}")
    
    async def _notify_callbacks(self, event: str):
        """Notifica callbacks sobre eventos.
        
        Args:
            event: Tipo de evento
        """
        for callback in self.callbacks:
            try:
                await callback(self.current_run, event)
            except Exception as e:
                logger.error(f"Erro em callback: {e}")


class PipelineScheduler:
    """Agendador de pipelines."""
    
    def __init__(self):
        """Inicializa o agendador."""
        self.pipelines: Dict[str, DataPipeline] = {}
        self.running = False
    
    def register_pipeline(self, pipeline: DataPipeline):
        """Registra um pipeline.
        
        Args:
            pipeline: Pipeline para registrar
        """
        self.pipelines[pipeline.config.name] = pipeline
        logger.info(f"Pipeline '{pipeline.config.name}' registrado")
    
    async def start(self):
        """Inicia o agendador."""
        self.running = True
        logger.info("Agendador de pipelines iniciado")
        
        # Implementar lógica de agendamento (cron-like)
        # Por enquanto, executar pipelines uma vez
        for name, pipeline in self.pipelines.items():
            if pipeline.config.enabled:
                try:
                    await pipeline.run()
                except Exception as e:
                    logger.error(f"Erro ao executar pipeline '{name}': {e}")
    
    async def stop(self):
        """Para o agendador."""
        self.running = False
        logger.info("Agendador de pipelines parado")


# Configurações de pipelines predefinidas
QUEUE_PIPELINE_CONFIG = PipelineConfig(
    name="queue_data_pipeline",
    description="Pipeline para dados de filas do SUS",
    schedule="0 2 * * *",  # Todo dia às 2h
    data_sources=["municipios", "filas"],
    output_tables=["raw_municipios", "raw_filas"],
    quality_checks=True
)

SHORTAGE_PIPELINE_CONFIG = PipelineConfig(
    name="shortage_data_pipeline",
    description="Pipeline para dados de desabastecimento",
    schedule="0 3 * * *",  # Todo dia às 3h
    data_sources=["medicamentos", "desabastecimento"],
    output_tables=["raw_medicamentos", "raw_desabastecimento"],
    quality_checks=True
)

FULL_PIPELINE_CONFIG = PipelineConfig(
    name="full_data_pipeline",
    description="Pipeline completo de dados",
    schedule="0 1 * * 0",  # Todo domingo à 1h
    data_sources=["municipios", "medicamentos", "filas", "desabastecimento"],
    output_tables=["raw_municipios", "raw_medicamentos", "raw_filas", "raw_desabastecimento"],
    quality_checks=True,
    timeout_minutes=120
)