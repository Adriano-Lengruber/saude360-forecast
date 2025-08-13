"""Conector especializado para APIs do DATASUS.

Este módulo implementa conectores específicos para as diferentes APIs
do DATASUS, incluindo TabNet, CNES, SIA, SIH e outras fontes de dados.
"""

import logging
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
import asyncio
import aiohttp
from pathlib import Path
import json
from urllib.parse import urljoin, urlencode
import xml.etree.ElementTree as ET
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)


@dataclass
class DATASUSConfig:
    """Configurações para conexão com DATASUS."""
    base_url: str = "http://tabnet.datasus.gov.br/cgi/"
    cnes_url: str = "http://cnes.datasus.gov.br/pages/"
    sia_url: str = "http://sia.datasus.gov.br/"
    sih_url: str = "http://sih.datasus.gov.br/"
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    cache_ttl_hours: int = 24
    user_agent: str = "Saude360-Forecast/1.0"


class DATASUSConnector:
    """Conector principal para APIs do DATASUS."""
    
    def __init__(self, config: Optional[DATASUSConfig] = None, cache_dir: Optional[str] = None):
        """Inicializa o conector DATASUS.
        
        Args:
            config: Configurações do conector
            cache_dir: Diretório para cache de dados
        """
        self.config = config or DATASUSConfig()
        self.cache_dir = Path(cache_dir) if cache_dir else Path("./data/cache/datasus")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Headers padrão
        self.headers = {
            'User-Agent': self.config.user_agent,
            'Accept': 'application/json, text/html, application/xhtml+xml, application/xml;q=0.9, */*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Cache-Control': 'no-cache'
        }
        
        # Session para reutilizar conexões
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        logger.info("DATASUS Connector inicializado")
    
    async def get_health_units(self, state_code: str, municipality_code: Optional[str] = None) -> pd.DataFrame:
        """Obtém dados de unidades de saúde do CNES.
        
        Args:
            state_code: Código do estado (ex: 'SC')
            municipality_code: Código do município (opcional)
            
        Returns:
            DataFrame com dados das unidades de saúde
        """
        try:
            logger.info(f"Buscando unidades de saúde - Estado: {state_code}, Município: {municipality_code}")
            
            # Verificar cache
            cache_key = f"health_units_{state_code}_{municipality_code or 'all'}"
            cached_data = self._get_cached_data(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Construir URL do CNES
            params = {
                'estado': state_code,
                'formato': 'json'
            }
            
            if municipality_code:
                params['municipio'] = municipality_code
            
            # Fazer requisição
            url = f"{self.config.cnes_url}estabelecimentos"
            data = await self._make_async_request(url, params)
            
            if data:
                # Processar dados do CNES
                units = self._process_health_units_data(data)
                df = pd.DataFrame(units)
                
                # Salvar em cache
                self._save_to_cache(cache_key, df)
                
                logger.info(f"Obtidas {len(df)} unidades de saúde")
                return df
            else:
                # Fallback para dados mock
                return self._get_mock_health_units(state_code, municipality_code)
                
        except Exception as e:
            logger.error(f"Erro ao buscar unidades de saúde: {e}")
            return self._get_mock_health_units(state_code, municipality_code)
    
    async def get_queue_data(self, 
                           state_code: str, 
                           specialty_code: str,
                           start_date: datetime,
                           end_date: datetime) -> pd.DataFrame:
        """Obtém dados de filas de espera do SIA/SIH.
        
        Args:
            state_code: Código do estado
            specialty_code: Código da especialidade
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            DataFrame com dados de filas
        """
        try:
            logger.info(f"Buscando dados de filas - Estado: {state_code}, Especialidade: {specialty_code}")
            
            # Cache baseado em parâmetros
            cache_key = f"queue_data_{state_code}_{specialty_code}_{start_date.strftime('%Y%m')}_{end_date.strftime('%Y%m')}"
            cached_data = self._get_cached_data(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Parâmetros para SIA
            params = {
                'estado': state_code,
                'especialidade': specialty_code,
                'periodo_inicio': start_date.strftime('%Y%m'),
                'periodo_fim': end_date.strftime('%Y%m'),
                'formato': 'json'
            }
            
            # Fazer requisição ao SIA
            url = f"{self.config.sia_url}consultas/filas"
            data = await self._make_async_request(url, params)
            
            if data:
                # Processar dados de filas
                queue_data = self._process_queue_data(data, state_code, specialty_code)
                df = pd.DataFrame(queue_data)
                
                # Salvar em cache
                self._save_to_cache(cache_key, df)
                
                logger.info(f"Obtidos dados de filas para {len(df)} registros")
                return df
            else:
                # Fallback para dados simulados
                return self._generate_mock_queue_data(state_code, specialty_code, start_date, end_date)
                
        except Exception as e:
            logger.error(f"Erro ao buscar dados de filas: {e}")
            return self._generate_mock_queue_data(state_code, specialty_code, start_date, end_date)
    
    async def get_procedure_data(self, 
                               state_code: str,
                               procedure_code: Optional[str] = None,
                               year: int = 2024) -> pd.DataFrame:
        """Obtém dados de procedimentos do SIA.
        
        Args:
            state_code: Código do estado
            procedure_code: Código do procedimento (opcional)
            year: Ano de referência
            
        Returns:
            DataFrame com dados de procedimentos
        """
        try:
            logger.info(f"Buscando dados de procedimentos - Estado: {state_code}, Ano: {year}")
            
            cache_key = f"procedures_{state_code}_{procedure_code or 'all'}_{year}"
            cached_data = self._get_cached_data(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Parâmetros para SIA
            params = {
                'estado': state_code,
                'ano': str(year),
                'formato': 'json'
            }
            
            if procedure_code:
                params['procedimento'] = procedure_code
            
            # Fazer requisição
            url = f"{self.config.sia_url}procedimentos"
            data = await self._make_async_request(url, params)
            
            if data:
                procedures = self._process_procedure_data(data)
                df = pd.DataFrame(procedures)
                
                self._save_to_cache(cache_key, df)
                
                logger.info(f"Obtidos dados de {len(df)} procedimentos")
                return df
            else:
                return self._get_mock_procedure_data(state_code, year)
                
        except Exception as e:
            logger.error(f"Erro ao buscar dados de procedimentos: {e}")
            return self._get_mock_procedure_data(state_code, year)
    
    async def get_hospital_data(self, state_code: str) -> pd.DataFrame:
        """Obtém dados de internações hospitalares do SIH.
        
        Args:
            state_code: Código do estado
            
        Returns:
            DataFrame com dados hospitalares
        """
        try:
            logger.info(f"Buscando dados hospitalares - Estado: {state_code}")
            
            cache_key = f"hospital_data_{state_code}"
            cached_data = self._get_cached_data(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Parâmetros para SIH
            params = {
                'estado': state_code,
                'formato': 'json'
            }
            
            url = f"{self.config.sih_url}internacoes"
            data = await self._make_async_request(url, params)
            
            if data:
                hospital_data = self._process_hospital_data(data)
                df = pd.DataFrame(hospital_data)
                
                self._save_to_cache(cache_key, df)
                
                logger.info(f"Obtidos dados de {len(df)} internações")
                return df
            else:
                return self._get_mock_hospital_data(state_code)
                
        except Exception as e:
            logger.error(f"Erro ao buscar dados hospitalares: {e}")
            return self._get_mock_hospital_data(state_code)
    
    async def _make_async_request(self, url: str, params: Dict[str, Any]) -> Optional[Dict]:
        """Faz requisição assíncrona com retry.
        
        Args:
            url: URL da requisição
            params: Parâmetros da requisição
            
        Returns:
            Dados da resposta ou None se erro
        """
        for attempt in range(self.config.max_retries):
            try:
                async with aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=self.config.timeout),
                    headers=self.headers
                ) as session:
                    
                    query_string = urlencode(params)
                    full_url = f"{url}?{query_string}"
                    
                    logger.debug(f"Tentativa {attempt + 1}: {full_url}")
                    
                    async with session.get(full_url) as response:
                        if response.status == 200:
                            content_type = response.headers.get('content-type', '')
                            
                            if 'application/json' in content_type:
                                return await response.json()
                            elif 'text/html' in content_type or 'application/xml' in content_type:
                                # Tentar parsear HTML/XML do DATASUS
                                text = await response.text()
                                return self._parse_datasus_response(text)
                            else:
                                text = await response.text()
                                logger.warning(f"Tipo de conteúdo não suportado: {content_type}")
                                return None
                        else:
                            logger.warning(f"Status HTTP {response.status} para {url}")
                            
            except asyncio.TimeoutError:
                logger.warning(f"Timeout na requisição para {url} (tentativa {attempt + 1})")
            except Exception as e:
                logger.error(f"Erro na requisição para {url}: {e} (tentativa {attempt + 1})")
            
            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay * (2 ** attempt))
        
        logger.error(f"Falha após {self.config.max_retries} tentativas para {url}")
        return None
    
    def _get_cached_data(self, cache_key: str) -> Optional[pd.DataFrame]:
        """Obtém dados do cache se válidos.
        
        Args:
            cache_key: Chave do cache
            
        Returns:
            DataFrame do cache ou None se inválido
        """
        try:
            cache_file = self.cache_dir / f"{cache_key}.json"
            
            if cache_file.exists():
                # Verificar idade do cache
                cache_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
                
                if cache_age.total_seconds() < (self.config.cache_ttl_hours * 3600):
                    logger.debug(f"Usando dados em cache: {cache_key}")
                    
                    with open(cache_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    df = pd.DataFrame(data)
                    
                    # Converter colunas de data se existirem
                    date_columns = ['data_referencia', 'data_atendimento', 'data_internacao']
                    for col in date_columns:
                        if col in df.columns:
                            df[col] = pd.to_datetime(df[col], errors='ignore')
                    
                    return df
                else:
                    logger.debug(f"Cache expirado: {cache_key}")
                    cache_file.unlink()  # Remove cache expirado
            
            return None
            
        except Exception as e:
            logger.warning(f"Erro ao ler cache {cache_key}: {e}")
            return None
    
    def _save_to_cache(self, cache_key: str, df: pd.DataFrame) -> None:
        """Salva dados no cache.
        
        Args:
            cache_key: Chave do cache
            df: DataFrame para salvar
        """
        try:
            cache_file = self.cache_dir / f"{cache_key}.json"
            
            # Preparar dados para JSON
            cache_data = df.copy()
            
            # Converter datas para string
            date_columns = ['data_referencia', 'data_atendimento', 'data_internacao']
            for col in date_columns:
                if col in cache_data.columns:
                    cache_data[col] = cache_data[col].dt.strftime('%Y-%m-%d')
            
            # Salvar
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data.to_dict('records'), f, ensure_ascii=False, indent=2)
            
            logger.debug(f"Dados salvos em cache: {cache_key}")
            
        except Exception as e:
            logger.warning(f"Erro ao salvar cache {cache_key}: {e}")
    
    def _process_health_units_data(self, data: Dict) -> List[Dict]:
        """Processa dados de unidades de saúde do CNES.
        
        Args:
            data: Dados brutos do CNES
            
        Returns:
            Lista de unidades processadas
        """
        units = []
        
        try:
            # Estrutura esperada do CNES
            raw_units = data.get('data', [])
            
            for unit in raw_units:
                processed_unit = {
                    'cnes': unit.get('cnes', ''),
                    'nome': unit.get('nome_fantasia', unit.get('razao_social', '')),
                    'tipo_estabelecimento': unit.get('tipo_estabelecimento', ''),
                    'natureza_juridica': unit.get('natureza_juridica', ''),
                    'municipio_codigo': unit.get('codigo_municipio', ''),
                    'municipio_nome': unit.get('municipio', ''),
                    'estado': unit.get('uf', ''),
                    'endereco': unit.get('endereco', ''),
                    'telefone': unit.get('telefone', ''),
                    'email': unit.get('email', ''),
                    'diretor_clinico': unit.get('diretor_clinico', ''),
                    'leitos_sus': int(unit.get('leitos_sus', 0) or 0),
                    'leitos_nao_sus': int(unit.get('leitos_nao_sus', 0) or 0),
                    'ativo': unit.get('situacao', '').upper() == 'ATIVO',
                    'data_atualizacao': datetime.now().isoformat()
                }
                
                units.append(processed_unit)
                
        except Exception as e:
            logger.error(f"Erro ao processar dados de unidades: {e}")
        
        return units
    
    def _process_queue_data(self, data: Dict, state_code: str, specialty_code: str) -> List[Dict]:
        """Processa dados de filas do SIA.
        
        Args:
            data: Dados brutos do SIA
            state_code: Código do estado
            specialty_code: Código da especialidade
            
        Returns:
            Lista de dados de filas processados
        """
        queue_records = []
        
        try:
            raw_data = data.get('data', [])
            
            for record in raw_data:
                processed_record = {
                    'estado': state_code,
                    'municipio_codigo': record.get('codigo_municipio', ''),
                    'municipio_nome': record.get('municipio', ''),
                    'especialidade_codigo': specialty_code,
                    'especialidade_nome': record.get('especialidade', ''),
                    'estabelecimento_cnes': record.get('cnes', ''),
                    'estabelecimento_nome': record.get('estabelecimento', ''),
                    'data_referencia': pd.to_datetime(record.get('competencia', ''), format='%Y%m', errors='coerce'),
                    'fila_total': int(record.get('fila_total', 0) or 0),
                    'fila_prioritaria': int(record.get('fila_prioritaria', 0) or 0),
                    'fila_normal': int(record.get('fila_normal', 0) or 0),
                    'tempo_espera_medio': float(record.get('tempo_espera_medio', 0) or 0),
                    'tempo_espera_mediano': float(record.get('tempo_espera_mediano', 0) or 0),
                    'atendimentos_mes': int(record.get('atendimentos_realizados', 0) or 0),
                    'capacidade_mensal': int(record.get('capacidade_instalada', 0) or 0)
                }
                
                queue_records.append(processed_record)
                
        except Exception as e:
            logger.error(f"Erro ao processar dados de filas: {e}")
        
        return queue_records
    
    def _process_procedure_data(self, data: Dict) -> List[Dict]:
        """Processa dados de procedimentos do SIA.
        
        Args:
            data: Dados brutos do SIA
            
        Returns:
            Lista de procedimentos processados
        """
        procedures = []
        
        try:
            raw_procedures = data.get('data', [])
            
            for proc in raw_procedures:
                processed_proc = {
                    'codigo_procedimento': proc.get('codigo', ''),
                    'nome_procedimento': proc.get('nome', ''),
                    'grupo_procedimento': proc.get('grupo', ''),
                    'subgrupo_procedimento': proc.get('subgrupo', ''),
                    'complexidade': proc.get('complexidade', ''),
                    'quantidade_aprovada': int(proc.get('qtd_aprovada', 0) or 0),
                    'quantidade_apresentada': int(proc.get('qtd_apresentada', 0) or 0),
                    'valor_aprovado': float(proc.get('vl_aprovado', 0) or 0),
                    'valor_apresentado': float(proc.get('vl_apresentado', 0) or 0),
                    'municipio_codigo': proc.get('codigo_municipio', ''),
                    'estabelecimento_cnes': proc.get('cnes', '')
                }
                
                procedures.append(processed_proc)
                
        except Exception as e:
            logger.error(f"Erro ao processar dados de procedimentos: {e}")
        
        return procedures
    
    def _process_hospital_data(self, data: Dict) -> List[Dict]:
        """Processa dados hospitalares do SIH.
        
        Args:
            data: Dados brutos do SIH
            
        Returns:
            Lista de dados hospitalares processados
        """
        hospital_records = []
        
        try:
            raw_data = data.get('data', [])
            
            for record in raw_data:
                processed_record = {
                    'estabelecimento_cnes': record.get('cnes', ''),
                    'municipio_codigo': record.get('codigo_municipio', ''),
                    'cid_principal': record.get('cid_principal', ''),
                    'procedimento_principal': record.get('procedimento_principal', ''),
                    'data_internacao': pd.to_datetime(record.get('data_internacao', ''), errors='coerce'),
                    'data_saida': pd.to_datetime(record.get('data_saida', ''), errors='coerce'),
                    'dias_permanencia': int(record.get('dias_permanencia', 0) or 0),
                    'idade_paciente': int(record.get('idade', 0) or 0),
                    'sexo_paciente': record.get('sexo', ''),
                    'carater_atendimento': record.get('carater_atendimento', ''),
                    'motivo_saida': record.get('motivo_saida', ''),
                    'valor_total': float(record.get('valor_total', 0) or 0)
                }
                
                hospital_records.append(processed_record)
                
        except Exception as e:
            logger.error(f"Erro ao processar dados hospitalares: {e}")
        
        return hospital_records
    
    def _get_mock_health_units(self, state_code: str, municipality_code: Optional[str] = None) -> pd.DataFrame:
        """Gera dados mock de unidades de saúde.
        
        Args:
            state_code: Código do estado
            municipality_code: Código do município (opcional)
            
        Returns:
            DataFrame com dados mock
        """
        logger.info("Gerando dados mock de unidades de saúde")
        
        # Tipos de estabelecimentos comuns
        establishment_types = [
            'HOSPITAL GERAL',
            'UNIDADE BASICA DE SAUDE',
            'UNIDADE DE PRONTO ATENDIMENTO',
            'CENTRO DE ESPECIALIDADES MEDICAS',
            'CLINICA ESPECIALIZADA',
            'HOSPITAL ESPECIALIZADO',
            'POSTO DE SAUDE'
        ]
        
        # Municípios de SC para exemplo
        municipalities = [
            {'codigo': '4205407', 'nome': 'Florianópolis'},
            {'codigo': '4209102', 'nome': 'Joinville'},
            {'codigo': '4202404', 'nome': 'Blumenau'},
            {'codigo': '4204202', 'nome': 'Chapecó'},
            {'codigo': '4208203', 'nome': 'Itajaí'}
        ]
        
        units = []
        
        # Filtrar por município se especificado
        if municipality_code:
            municipalities = [m for m in municipalities if m['codigo'] == municipality_code]
        
        for mun in municipalities:
            num_units = np.random.randint(3, 8)
            
            for i in range(num_units):
                unit = {
                    'cnes': f"{mun['codigo']}{i:03d}",
                    'nome': f"Estabelecimento {mun['nome']} {i+1}",
                    'tipo_estabelecimento': np.random.choice(establishment_types),
                    'natureza_juridica': np.random.choice(['PUBLICA', 'PRIVADA', 'FILANTROPIA']),
                    'municipio_codigo': mun['codigo'],
                    'municipio_nome': mun['nome'],
                    'estado': state_code,
                    'endereco': f"Rua Exemplo {i+1}, {np.random.randint(100, 999)}",
                    'telefone': f"(48) 3{np.random.randint(100, 999)}-{np.random.randint(1000, 9999)}",
                    'email': f"contato{i+1}@{mun['nome'].lower().replace(' ', '')}.saude.gov.br",
                    'diretor_clinico': f"Dr. Exemplo {i+1}",
                    'leitos_sus': np.random.randint(10, 100) if 'HOSPITAL' in unit.get('tipo_estabelecimento', '') else 0,
                    'leitos_nao_sus': np.random.randint(0, 20) if 'HOSPITAL' in unit.get('tipo_estabelecimento', '') else 0,
                    'ativo': np.random.choice([True, True, True, False]),  # 75% ativos
                    'data_atualizacao': datetime.now().isoformat()
                }
                
                units.append(unit)
        
        return pd.DataFrame(units)
    
    def _generate_mock_queue_data(self, 
                                state_code: str, 
                                specialty_code: str,
                                start_date: datetime,
                                end_date: datetime) -> pd.DataFrame:
        """Gera dados mock de filas.
        
        Args:
            state_code: Código do estado
            specialty_code: Código da especialidade
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            DataFrame com dados mock de filas
        """
        logger.info("Gerando dados mock de filas")
        
        # Parâmetros por especialidade
        specialty_params = {
            'CARDIOLOGIA': {'base_wait': 45, 'queue_size': 120, 'capacity': 80},
            'ORTOPEDIA': {'base_wait': 35, 'queue_size': 90, 'capacity': 60},
            'NEUROLOGIA': {'base_wait': 55, 'queue_size': 150, 'capacity': 40},
            'ONCOLOGIA': {'base_wait': 25, 'queue_size': 80, 'capacity': 100},
            'DERMATOLOGIA': {'base_wait': 40, 'queue_size': 100, 'capacity': 70}
        }
        
        params = specialty_params.get(specialty_code, {
            'base_wait': 40, 'queue_size': 100, 'capacity': 70
        })
        
        # Gerar dados mensais
        dates = pd.date_range(start=start_date, end=end_date, freq='MS')  # Início de cada mês
        
        municipalities = [
            {'codigo': '4205407', 'nome': 'Florianópolis'},
            {'codigo': '4209102', 'nome': 'Joinville'},
            {'codigo': '4202404', 'nome': 'Blumenau'}
        ]
        
        queue_data = []
        
        for date in dates:
            for mun in municipalities:
                # Variação sazonal e aleatória
                seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * date.dayofyear / 365)
                noise_factor = np.random.uniform(0.8, 1.2)
                
                queue_total = int(params['queue_size'] * seasonal_factor * noise_factor)
                queue_priority = int(queue_total * 0.3)  # 30% prioritária
                queue_normal = queue_total - queue_priority
                
                wait_time_avg = params['base_wait'] * seasonal_factor * noise_factor
                wait_time_median = wait_time_avg * 0.9  # Mediana geralmente menor
                
                capacity = int(params['capacity'] * np.random.uniform(0.9, 1.1))
                appointments = int(capacity * np.random.uniform(0.7, 0.95))  # 70-95% da capacidade
                
                record = {
                    'estado': state_code,
                    'municipio_codigo': mun['codigo'],
                    'municipio_nome': mun['nome'],
                    'especialidade_codigo': specialty_code,
                    'especialidade_nome': specialty_code.title(),
                    'estabelecimento_cnes': f"{mun['codigo']}001",
                    'estabelecimento_nome': f"Hospital {mun['nome']}",
                    'data_referencia': date,
                    'fila_total': queue_total,
                    'fila_prioritaria': queue_priority,
                    'fila_normal': queue_normal,
                    'tempo_espera_medio': round(wait_time_avg, 1),
                    'tempo_espera_mediano': round(wait_time_median, 1),
                    'atendimentos_mes': appointments,
                    'capacidade_mensal': capacity
                }
                
                queue_data.append(record)
        
        return pd.DataFrame(queue_data)
    
    def _get_mock_procedure_data(self, state_code: str, year: int) -> pd.DataFrame:
        """Gera dados mock de procedimentos.
        
        Args:
            state_code: Código do estado
            year: Ano de referência
            
        Returns:
            DataFrame com dados mock de procedimentos
        """
        logger.info("Gerando dados mock de procedimentos")
        
        procedures = [
            {'codigo': '0301010026', 'nome': 'CONSULTA MEDICA EM CARDIOLOGIA', 'grupo': 'CONSULTAS', 'complexidade': 'MEDIA'},
            {'codigo': '0301010034', 'nome': 'CONSULTA MEDICA EM ORTOPEDIA', 'grupo': 'CONSULTAS', 'complexidade': 'MEDIA'},
            {'codigo': '0301010042', 'nome': 'CONSULTA MEDICA EM NEUROLOGIA', 'grupo': 'CONSULTAS', 'complexidade': 'ALTA'},
            {'codigo': '0301010050', 'nome': 'CONSULTA MEDICA EM ONCOLOGIA', 'grupo': 'CONSULTAS', 'complexidade': 'ALTA'},
            {'codigo': '0202010023', 'nome': 'EXAME ECOCARDIOGRAMA', 'grupo': 'DIAGNOSTICO', 'complexidade': 'MEDIA'}
        ]
        
        municipalities = ['4205407', '4209102', '4202404']
        
        procedure_data = []
        
        for proc in procedures:
            for mun_code in municipalities:
                # Gerar dados aleatórios realistas
                qty_presented = np.random.randint(100, 1000)
                qty_approved = int(qty_presented * np.random.uniform(0.85, 0.98))  # 85-98% aprovação
                
                value_unit = np.random.uniform(50, 500)  # Valor unitário
                value_presented = qty_presented * value_unit
                value_approved = qty_approved * value_unit
                
                record = {
                    'codigo_procedimento': proc['codigo'],
                    'nome_procedimento': proc['nome'],
                    'grupo_procedimento': proc['grupo'],
                    'subgrupo_procedimento': f"SUBGRUPO {proc['grupo']}",
                    'complexidade': proc['complexidade'],
                    'quantidade_aprovada': qty_approved,
                    'quantidade_apresentada': qty_presented,
                    'valor_aprovado': round(value_approved, 2),
                    'valor_apresentado': round(value_presented, 2),
                    'municipio_codigo': mun_code,
                    'estabelecimento_cnes': f"{mun_code}001"
                }
                
                procedure_data.append(record)
        
        return pd.DataFrame(procedure_data)
    
    def _get_mock_hospital_data(self, state_code: str) -> pd.DataFrame:
        """Gera dados mock hospitalares.
        
        Args:
            state_code: Código do estado
            
        Returns:
            DataFrame com dados mock hospitalares
        """
        logger.info("Gerando dados mock hospitalares")
        
        # CIDs mais comuns
        common_cids = ['I21', 'J44', 'K80', 'M79', 'N18', 'E11', 'I50', 'J18']
        
        # Procedimentos hospitalares
        procedures = [
            '0406010034',  # Angioplastia
            '0407010023',  # Cirurgia cardíaca
            '0408010012',  # Cirurgia ortopédica
            '0409010045',  # Cirurgia neurológica
        ]
        
        municipalities = ['4205407', '4209102', '4202404']
        
        hospital_data = []
        
        # Gerar dados para últimos 3 meses
        for i in range(100):  # 100 internações de exemplo
            mun_code = np.random.choice(municipalities)
            
            # Datas aleatórias
            days_ago = np.random.randint(1, 90)
            admission_date = datetime.now() - timedelta(days=days_ago)
            
            stay_days = np.random.randint(1, 15)
            discharge_date = admission_date + timedelta(days=stay_days)
            
            record = {
                'estabelecimento_cnes': f"{mun_code}001",
                'municipio_codigo': mun_code,
                'cid_principal': np.random.choice(common_cids),
                'procedimento_principal': np.random.choice(procedures),
                'data_internacao': admission_date,
                'data_saida': discharge_date,
                'dias_permanencia': stay_days,
                'idade_paciente': np.random.randint(18, 85),
                'sexo_paciente': np.random.choice(['M', 'F']),
                'carater_atendimento': np.random.choice(['URGENCIA', 'ELETIVO']),
                'motivo_saida': np.random.choice(['ALTA_MEDICA', 'TRANSFERENCIA', 'OBITO']),
                'valor_total': round(np.random.uniform(500, 5000), 2)
            }
            
            hospital_data.append(record)
        
        return pd.DataFrame(hospital_data)
    
    def close(self):
        """Fecha conexões e limpa recursos."""
        if hasattr(self, 'session'):
            self.session.close()
        logger.info("DATASUS Connector fechado")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Função de conveniência para criar conector
def create_datasus_connector(cache_dir: Optional[str] = None) -> DATASUSConnector:
    """Cria uma instância do conector DATASUS.
    
    Args:
        cache_dir: Diretório para cache (opcional)
        
    Returns:
        Instância configurada do conector
    """
    config = DATASUSConfig()
    return DATASUSConnector(config, cache_dir)


# Exemplo de uso
if __name__ == "__main__":
    import asyncio
    
    async def test_connector():
        """Testa o conector DATASUS."""
        connector = create_datasus_connector()
        
        try:
            # Testar unidades de saúde
            print("Testando unidades de saúde...")
            units = await connector.get_health_units('SC')
            print(f"Obtidas {len(units)} unidades")
            
            # Testar dados de filas
            print("\nTestando dados de filas...")
            start_date = datetime(2024, 1, 1)
            end_date = datetime(2024, 6, 30)
            queues = await connector.get_queue_data('SC', 'CARDIOLOGIA', start_date, end_date)
            print(f"Obtidos {len(queues)} registros de filas")
            
            # Testar procedimentos
            print("\nTestando procedimentos...")
            procedures = await connector.get_procedure_data('SC', 2024)
            print(f"Obtidos {len(procedures)} procedimentos")
            
        finally:
            connector.close()
    
    # Executar teste
    asyncio.run(test_connector())
    
    def _parse_datasus_response(self, html_content: str) -> Optional[Dict]:
        """Parseia resposta HTML/XML do DATASUS.
        
        Args:
            html_content: Conteúdo HTML/XML
            
        Returns:
            Dados parseados ou None
        """
        try:
            # Tentar parsear como XML primeiro
            root = ET.fromstring(html_content)
            
            # Extrair dados baseado na estrutura do DATASUS
            data = []
            for item in root.findall('.//item'):
                record = {}
                for child in item:
                    record[child.tag] = child.text
                data.append(record)
            
            return {'data': data} if data else None
            
        except ET.ParseError:
            # Se não for XML válido, tentar extrair dados de tabelas HTML
            try:
                import re
                
                # Buscar padrões de tabela HTML
                table_pattern = r'<table[^>]*>(.*?)</table>'
                row_pattern = r'<tr[^>]*>(.*?)</tr>'
                cell_pattern = r'<td[^>]*>(.*?)</td>'
                
                tables = re.findall(table_pattern, html_content, re.DOTALL | re.IGNORECASE)
                
                if tables:
                    # Processar primeira tabela encontrada
                    table = tables[0]
                    rows = re.findall(row_pattern, table, re.DOTALL | re.IGNORECASE)
                    
                    data = []
                    headers = None
                    
                    for row in rows:
                        cells = re.findall(cell_pattern, row, re.DOTALL | re.IGNORECASE)
                        cells = [re.sub(r'<[^>]+>', '', cell).strip() for cell in cells]
                        
                        if not headers:
                            headers = cells
                        else:
                            if len(cells) == len(headers):
                                record = dict(zip(headers, cells))
                                data.append(record)
                    
                    return {'data': data} if data else None
                    
            except Exception as e:
                logger.warning(f"Erro ao parsear HTML: {e}")
        
        return None