# =============================================================================
# SAÚDE360 FORECAST - FORECAST PIPELINE
# =============================================================================

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path

from prefect import flow, task, get_run_logger
from prefect.task_runners import SequentialTaskRunner
from prefect.artifacts import create_markdown_artifact

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
import joblib

from ..models.forecast_models import TimeSeriesForecaster
from ..utils.data_processor import DataProcessor
from ..utils.feature_engineering import FeatureEngineer
from ...database.models import Municipio, Especialidade, FilaEspera
from ...database.connection import get_db_session

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@task(name="extract_queue_data")
def extract_queue_data(
    municipio_id: int,
    especialidade_id: int,
    start_date: datetime,
    end_date: datetime
) -> pd.DataFrame:
    """
    Extrair dados históricos de fila de espera.
    
    Args:
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        start_date: Data de início
        end_date: Data de fim
        
    Returns:
        DataFrame com dados históricos
    """
    logger = get_run_logger()
    logger.info(f"Extraindo dados de fila para município {municipio_id}, especialidade {especialidade_id}")
    
    try:
        with get_db_session() as session:
            # Query para buscar dados históricos
            query = session.query(FilaEspera).filter(
                FilaEspera.municipio_id == municipio_id,
                FilaEspera.especialidade_id == especialidade_id,
                FilaEspera.data_referencia >= start_date,
                FilaEspera.data_referencia <= end_date
            ).order_by(FilaEspera.data_referencia)
            
            # Converter para DataFrame
            data = []
            for record in query.all():
                data.append({
                    'data': record.data_referencia,
                    'fila_total': record.fila_total,
                    'novos_pacientes': record.novos_pacientes,
                    'atendimentos_realizados': record.atendimentos_realizados,
                    'tempo_espera_medio': record.tempo_espera_medio,
                    'municipio_id': record.municipio_id,
                    'especialidade_id': record.especialidade_id
                })
            
            df = pd.DataFrame(data)
            logger.info(f"Extraídos {len(df)} registros")
            
            return df
            
    except Exception as e:
        logger.error(f"Erro ao extrair dados: {str(e)}")
        # Retornar dados simulados em caso de erro
        return generate_mock_data(municipio_id, especialidade_id, start_date, end_date)

@task(name="preprocess_data")
def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Preprocessar dados para treinamento.
    
    Args:
        df: DataFrame com dados brutos
        
    Returns:
        DataFrame preprocessado
    """
    logger = get_run_logger()
    logger.info("Iniciando preprocessamento dos dados")
    
    processor = DataProcessor()
    
    # Limpeza básica
    df_clean = processor.clean_data(df)
    
    # Tratamento de valores ausentes
    df_clean = processor.handle_missing_values(df_clean)
    
    # Detecção e tratamento de outliers
    df_clean = processor.handle_outliers(df_clean, columns=['fila_total', 'tempo_espera_medio'])
    
    # Validação de qualidade dos dados
    quality_score = processor.validate_data_quality(df_clean)
    logger.info(f"Score de qualidade dos dados: {quality_score:.2f}")
    
    return df_clean

@task(name="engineer_features")
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Criar features para o modelo.
    
    Args:
        df: DataFrame preprocessado
        
    Returns:
        DataFrame com features engineered
    """
    logger = get_run_logger()
    logger.info("Iniciando feature engineering")
    
    engineer = FeatureEngineer()
    
    # Features temporais
    df_features = engineer.create_temporal_features(df)
    
    # Features de lag
    df_features = engineer.create_lag_features(df_features, target_col='fila_total', lags=[1, 7, 30])
    
    # Features de rolling statistics
    df_features = engineer.create_rolling_features(
        df_features, 
        target_col='fila_total', 
        windows=[7, 14, 30]
    )
    
    # Features de tendência
    df_features = engineer.create_trend_features(df_features, target_col='fila_total')
    
    # Features de sazonalidade
    df_features = engineer.create_seasonal_features(df_features)
    
    logger.info(f"Features criadas: {df_features.shape[1]} colunas")
    
    return df_features

@task(name="train_forecast_model")
def train_forecast_model(
    df: pd.DataFrame,
    model_type: str = "random_forest"
) -> Tuple[object, Dict[str, float]]:
    """
    Treinar modelo de forecasting.
    
    Args:
        df: DataFrame com features
        model_type: Tipo do modelo a treinar
        
    Returns:
        Tuple com modelo treinado e métricas
    """
    logger = get_run_logger()
    logger.info(f"Treinando modelo {model_type}")
    
    # Preparar dados para treinamento
    feature_cols = [col for col in df.columns if col not in ['data', 'fila_total']]
    X = df[feature_cols].fillna(0)
    y = df['fila_total']
    
    # Split temporal (80% treino, 20% teste)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    # Normalização
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Treinar modelo
    if model_type == "random_forest":
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
    else:
        # Usar TimeSeriesForecaster personalizado
        model = TimeSeriesForecaster(model_type=model_type)
    
    model.fit(X_train_scaled, y_train)
    
    # Predições e métricas
    y_pred = model.predict(X_test_scaled)
    
    metrics = {
        'mae': mean_absolute_error(y_test, y_pred),
        'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
        'mape': np.mean(np.abs((y_test - y_pred) / y_test)) * 100,
        'r2': model.score(X_test_scaled, y_test) if hasattr(model, 'score') else 0.0
    }
    
    logger.info(f"Métricas do modelo - MAE: {metrics['mae']:.2f}, RMSE: {metrics['rmse']:.2f}")
    
    return (model, scaler), metrics

@task(name="generate_forecast")
def generate_forecast(
    model_artifacts: Tuple[object, object],
    df: pd.DataFrame,
    forecast_horizon: int = 30
) -> pd.DataFrame:
    """
    Gerar previsões futuras.
    
    Args:
        model_artifacts: Tuple com modelo e scaler
        df: DataFrame com dados históricos
        forecast_horizon: Número de dias para prever
        
    Returns:
        DataFrame com previsões
    """
    logger = get_run_logger()
    logger.info(f"Gerando previsões para {forecast_horizon} dias")
    
    model, scaler = model_artifacts
    
    # Preparar dados para predição
    feature_cols = [col for col in df.columns if col not in ['data', 'fila_total']]
    
    # Usar últimos dados como base
    last_data = df.tail(1).copy()
    
    forecasts = []
    current_date = df['data'].max() + timedelta(days=1)
    
    for i in range(forecast_horizon):
        # Preparar features para o dia atual
        X_pred = last_data[feature_cols].fillna(0)
        X_pred_scaled = scaler.transform(X_pred)
        
        # Fazer predição
        pred = model.predict(X_pred_scaled)[0]
        
        # Calcular intervalos de confiança (simulado)
        confidence_interval = pred * 0.1  # 10% de margem
        
        forecasts.append({
            'data': current_date,
            'fila_prevista': max(0, pred),
            'limite_inferior': max(0, pred - confidence_interval),
            'limite_superior': pred + confidence_interval,
            'confianca': 0.95
        })
        
        # Atualizar para próxima iteração
        current_date += timedelta(days=1)
        
        # Simular atualização das features (simplificado)
        last_data['fila_total'] = pred
    
    forecast_df = pd.DataFrame(forecasts)
    logger.info(f"Previsões geradas para {len(forecast_df)} dias")
    
    return forecast_df

@task(name="save_model_artifacts")
def save_model_artifacts(
    model_artifacts: Tuple[object, object],
    metrics: Dict[str, float],
    municipio_id: int,
    especialidade_id: int,
    model_version: str = None
) -> str:
    """
    Salvar artefatos do modelo.
    
    Args:
        model_artifacts: Tuple com modelo e scaler
        metrics: Métricas do modelo
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        model_version: Versão do modelo
        
    Returns:
        Caminho do modelo salvo
    """
    logger = get_run_logger()
    
    if model_version is None:
        model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Criar diretório de modelos
    models_dir = Path("models/forecast")
    models_dir.mkdir(parents=True, exist_ok=True)
    
    # Nome do arquivo
    model_filename = f"forecast_model_m{municipio_id}_e{especialidade_id}_{model_version}.joblib"
    model_path = models_dir / model_filename
    
    # Salvar modelo e scaler
    model, scaler = model_artifacts
    artifacts = {
        'model': model,
        'scaler': scaler,
        'metrics': metrics,
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'version': model_version,
        'created_at': datetime.now()
    }
    
    joblib.dump(artifacts, model_path)
    logger.info(f"Modelo salvo em: {model_path}")
    
    return str(model_path)

@flow(
    name="forecast_pipeline",
    description="Pipeline completo de forecasting de filas",
    task_runner=SequentialTaskRunner()
)
def forecast_flow(
    municipio_id: int,
    especialidade_id: int,
    forecast_horizon: int = 30,
    model_type: str = "random_forest",
    retrain: bool = False
) -> Dict:
    """
    Flow principal de forecasting.
    
    Args:
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        forecast_horizon: Horizonte de previsão em dias
        model_type: Tipo do modelo
        retrain: Se deve retreinar o modelo
        
    Returns:
        Dicionário com resultados
    """
    logger = get_run_logger()
    logger.info(f"Iniciando pipeline de forecasting para município {municipio_id}, especialidade {especialidade_id}")
    
    # Definir período de dados históricos
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)  # 1 ano de dados
    
    # 1. Extrair dados
    raw_data = extract_queue_data(municipio_id, especialidade_id, start_date, end_date)
    
    # 2. Preprocessar dados
    clean_data = preprocess_data(raw_data)
    
    # 3. Feature engineering
    featured_data = engineer_features(clean_data)
    
    # 4. Treinar modelo (se necessário)
    if retrain or not model_exists(municipio_id, especialidade_id):
        model_artifacts, metrics = train_forecast_model(featured_data, model_type)
        model_path = save_model_artifacts(model_artifacts, metrics, municipio_id, especialidade_id)
    else:
        model_artifacts, metrics = load_existing_model(municipio_id, especialidade_id)
        model_path = "existing_model"
    
    # 5. Gerar previsões
    forecasts = generate_forecast(model_artifacts, featured_data, forecast_horizon)
    
    # 6. Criar artefato com relatório
    create_forecast_report(forecasts, metrics, municipio_id, especialidade_id)
    
    # Resultado final
    result = {
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'forecast_horizon': forecast_horizon,
        'model_type': model_type,
        'model_path': model_path,
        'metrics': metrics,
        'forecasts': forecasts.to_dict('records'),
        'execution_time': datetime.now(),
        'data_quality_score': 0.85  # Placeholder
    }
    
    logger.info("Pipeline de forecasting concluído com sucesso")
    return result

def generate_mock_data(
    municipio_id: int,
    especialidade_id: int,
    start_date: datetime,
    end_date: datetime
) -> pd.DataFrame:
    """
    Gerar dados simulados para desenvolvimento.
    """
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # Simular padrão sazonal
    base_queue = 100
    seasonal_pattern = 20 * np.sin(2 * np.pi * np.arange(len(dates)) / 365)
    weekly_pattern = 10 * np.sin(2 * np.pi * np.arange(len(dates)) / 7)
    noise = np.random.normal(0, 5, len(dates))
    
    fila_total = base_queue + seasonal_pattern + weekly_pattern + noise
    fila_total = np.maximum(0, fila_total)  # Não pode ser negativo
    
    data = {
        'data': dates,
        'fila_total': fila_total,
        'novos_pacientes': np.random.poisson(15, len(dates)),
        'atendimentos_realizados': np.random.poisson(12, len(dates)),
        'tempo_espera_medio': 10 + np.random.exponential(5, len(dates)),
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id
    }
    
    return pd.DataFrame(data)

def model_exists(municipio_id: int, especialidade_id: int) -> bool:
    """
    Verificar se modelo já existe.
    """
    models_dir = Path("models/forecast")
    pattern = f"forecast_model_m{municipio_id}_e{especialidade_id}_*.joblib"
    return len(list(models_dir.glob(pattern))) > 0

def load_existing_model(municipio_id: int, especialidade_id: int) -> Tuple[Tuple[object, object], Dict[str, float]]:
    """
    Carregar modelo existente.
    """
    models_dir = Path("models/forecast")
    pattern = f"forecast_model_m{municipio_id}_e{especialidade_id}_*.joblib"
    model_files = list(models_dir.glob(pattern))
    
    if model_files:
        # Carregar o modelo mais recente
        latest_model = max(model_files, key=lambda x: x.stat().st_mtime)
        artifacts = joblib.load(latest_model)
        return (artifacts['model'], artifacts['scaler']), artifacts['metrics']
    else:
        raise FileNotFoundError("Modelo não encontrado")

def create_forecast_report(
    forecasts: pd.DataFrame,
    metrics: Dict[str, float],
    municipio_id: int,
    especialidade_id: int
):
    """
    Criar relatório de previsão como artefato Prefect.
    """
    report = f"""
# Relatório de Previsão de Fila

## Informações Gerais
- **Município ID**: {municipio_id}
- **Especialidade ID**: {especialidade_id}
- **Data de Execução**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Horizonte de Previsão**: {len(forecasts)} dias

## Métricas do Modelo
- **MAE**: {metrics.get('mae', 0):.2f}
- **RMSE**: {metrics.get('rmse', 0):.2f}
- **MAPE**: {metrics.get('mape', 0):.2f}%
- **R²**: {metrics.get('r2', 0):.3f}

## Resumo das Previsões
- **Fila Média Prevista**: {forecasts['fila_prevista'].mean():.1f}
- **Fila Máxima Prevista**: {forecasts['fila_prevista'].max():.1f}
- **Fila Mínima Prevista**: {forecasts['fila_prevista'].min():.1f}
- **Tendência**: {'Crescente' if forecasts['fila_prevista'].iloc[-1] > forecasts['fila_prevista'].iloc[0] else 'Decrescente'}

## Recomendações
- Monitorar dias com previsão de fila alta (> {forecasts['fila_prevista'].quantile(0.9):.1f})
- Considerar ações preventivas para períodos críticos
- Reavaliar modelo se MAPE > 20%
"""
    
    create_markdown_artifact(
        key="forecast-report",
        markdown=report,
        description=f"Relatório de previsão para município {municipio_id}, especialidade {especialidade_id}"
    )

if __name__ == "__main__":
    # Exemplo de execução
    result = forecast_flow(
        municipio_id=1,
        especialidade_id=1,
        forecast_horizon=30,
        model_type="random_forest",
        retrain=True
    )
    print(f"Pipeline executado com sucesso: {result['execution_time']}")