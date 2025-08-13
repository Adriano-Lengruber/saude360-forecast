# =============================================================================
# SAÚDE360 FORECAST - TRAINING PIPELINE
# =============================================================================

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import logging
from pathlib import Path
import json

from prefect import flow, task, get_run_logger
from prefect.task_runners import SequentialTaskRunner
from prefect.artifacts import create_table_artifact, create_markdown_artifact

from sklearn.model_selection import TimeSeriesSplit, GridSearchCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
import joblib

from ..models.forecast_models import TimeSeriesForecaster
from ..utils.data_processor import DataProcessor
from ..utils.feature_engineering import FeatureEngineer
from ..utils.model_evaluation import ModelEvaluator
from ...database.models import Municipio, Especialidade, FilaEspera
from ...database.connection import get_db_session

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@task(name="load_training_data")
def load_training_data(
    municipio_ids: List[int],
    especialidade_ids: List[int],
    start_date: datetime,
    end_date: datetime
) -> pd.DataFrame:
    """
    Carregar dados de treinamento para múltiplos municípios e especialidades.
    
    Args:
        municipio_ids: Lista de IDs de municípios
        especialidade_ids: Lista de IDs de especialidades
        start_date: Data de início
        end_date: Data de fim
        
    Returns:
        DataFrame consolidado com dados de treinamento
    """
    logger = get_run_logger()
    logger.info(f"Carregando dados de treinamento para {len(municipio_ids)} municípios e {len(especialidade_ids)} especialidades")
    
    all_data = []
    
    try:
        with get_db_session() as session:
            for municipio_id in municipio_ids:
                for especialidade_id in especialidade_ids:
                    # Query para buscar dados históricos
                    query = session.query(FilaEspera).filter(
                        FilaEspera.municipio_id == municipio_id,
                        FilaEspera.especialidade_id == especialidade_id,
                        FilaEspera.data_referencia >= start_date,
                        FilaEspera.data_referencia <= end_date
                    ).order_by(FilaEspera.data_referencia)
                    
                    # Converter para lista de dicionários
                    for record in query.all():
                        all_data.append({
                            'data': record.data_referencia,
                            'fila_total': record.fila_total,
                            'novos_pacientes': record.novos_pacientes,
                            'atendimentos_realizados': record.atendimentos_realizados,
                            'tempo_espera_medio': record.tempo_espera_medio,
                            'municipio_id': record.municipio_id,
                            'especialidade_id': record.especialidade_id
                        })
        
        df = pd.DataFrame(all_data)
        logger.info(f"Carregados {len(df)} registros de treinamento")
        
        return df
        
    except Exception as e:
        logger.error(f"Erro ao carregar dados: {str(e)}")
        # Retornar dados simulados em caso de erro
        return generate_training_mock_data(municipio_ids, especialidade_ids, start_date, end_date)

@task(name="validate_data_quality")
def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Validar qualidade dos dados de treinamento.
    
    Args:
        df: DataFrame com dados de treinamento
        
    Returns:
        Dicionário com métricas de qualidade
    """
    logger = get_run_logger()
    logger.info("Validando qualidade dos dados")
    
    processor = DataProcessor()
    
    # Métricas de qualidade
    quality_metrics = {
        'total_records': len(df),
        'missing_values': df.isnull().sum().to_dict(),
        'duplicate_records': df.duplicated().sum(),
        'date_range': {
            'start': df['data'].min().strftime('%Y-%m-%d') if not df.empty else None,
            'end': df['data'].max().strftime('%Y-%m-%d') if not df.empty else None,
            'days': (df['data'].max() - df['data'].min()).days if not df.empty else 0
        },
        'municipalities': df['municipio_id'].nunique(),
        'specialties': df['especialidade_id'].nunique(),
        'outliers_detected': 0,
        'data_completeness': 0.0,
        'overall_quality_score': 0.0
    }
    
    if not df.empty:
        # Detectar outliers
        numeric_cols = ['fila_total', 'novos_pacientes', 'atendimentos_realizados', 'tempo_espera_medio']
        outliers_count = 0
        
        for col in numeric_cols:
            if col in df.columns:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                outliers = ((df[col] < (Q1 - 1.5 * IQR)) | (df[col] > (Q3 + 1.5 * IQR))).sum()
                outliers_count += outliers
        
        quality_metrics['outliers_detected'] = outliers_count
        
        # Completude dos dados
        completeness = (1 - df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
        quality_metrics['data_completeness'] = round(completeness, 2)
        
        # Score geral de qualidade
        quality_score = processor.validate_data_quality(df)
        quality_metrics['overall_quality_score'] = round(quality_score, 2)
    
    logger.info(f"Qualidade dos dados - Score: {quality_metrics['overall_quality_score']}, Completude: {quality_metrics['data_completeness']}%")
    
    return quality_metrics

@task(name="prepare_training_features")
def prepare_training_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Preparar features para treinamento.
    
    Args:
        df: DataFrame com dados preprocessados
        
    Returns:
        Tuple com DataFrame de features e lista de nomes das features
    """
    logger = get_run_logger()
    logger.info("Preparando features para treinamento")
    
    processor = DataProcessor()
    engineer = FeatureEngineer()
    
    # Preprocessamento básico
    df_clean = processor.clean_data(df)
    df_clean = processor.handle_missing_values(df_clean)
    df_clean = processor.handle_outliers(df_clean, columns=['fila_total', 'tempo_espera_medio'])
    
    # Feature engineering
    df_features = engineer.create_temporal_features(df_clean)
    df_features = engineer.create_lag_features(df_features, target_col='fila_total', lags=[1, 7, 14, 30])
    df_features = engineer.create_rolling_features(df_features, target_col='fila_total', windows=[7, 14, 30])
    df_features = engineer.create_trend_features(df_features, target_col='fila_total')
    df_features = engineer.create_seasonal_features(df_features)
    
    # Features específicas por município/especialidade
    df_features = engineer.create_categorical_features(df_features, ['municipio_id', 'especialidade_id'])
    
    # Selecionar features para treinamento
    feature_columns = [col for col in df_features.columns 
                      if col not in ['data', 'fila_total'] and not col.startswith('target_')]
    
    logger.info(f"Features preparadas: {len(feature_columns)} colunas")
    
    return df_features, feature_columns

@task(name="split_training_data")
def split_training_data(
    df: pd.DataFrame,
    feature_columns: List[str],
    target_column: str = 'fila_total',
    test_size: float = 0.2
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Dividir dados em treino e teste (split temporal).
    
    Args:
        df: DataFrame com features
        feature_columns: Lista de colunas de features
        target_column: Nome da coluna target
        test_size: Proporção dos dados para teste
        
    Returns:
        Tuple com X_train, X_test, y_train, y_test
    """
    logger = get_run_logger()
    logger.info(f"Dividindo dados - {int((1-test_size)*100)}% treino, {int(test_size*100)}% teste")
    
    # Ordenar por data para split temporal
    df_sorted = df.sort_values('data')
    
    # Calcular índice de divisão
    split_idx = int(len(df_sorted) * (1 - test_size))
    
    # Dividir dados
    train_data = df_sorted.iloc[:split_idx]
    test_data = df_sorted.iloc[split_idx:]
    
    # Preparar features e target
    X_train = train_data[feature_columns].fillna(0)
    X_test = test_data[feature_columns].fillna(0)
    y_train = train_data[target_column]
    y_test = test_data[target_column]
    
    logger.info(f"Dados divididos - Treino: {len(X_train)}, Teste: {len(X_test)}")
    
    return X_train, X_test, y_train, y_test

@task(name="train_multiple_models")
def train_multiple_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    model_configs: Dict[str, Dict] = None
) -> Dict[str, Tuple[object, object, Dict[str, float]]]:
    """
    Treinar múltiplos modelos e comparar performance.
    
    Args:
        X_train: Features de treinamento
        y_train: Target de treinamento
        model_configs: Configurações dos modelos
        
    Returns:
        Dicionário com modelos treinados, scalers e métricas
    """
    logger = get_run_logger()
    logger.info("Treinando múltiplos modelos")
    
    if model_configs is None:
        model_configs = {
            'random_forest': {
                'model': RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1),
                'params': {
                    'n_estimators': [50, 100, 200],
                    'max_depth': [5, 10, 15],
                    'min_samples_split': [2, 5, 10]
                }
            },
            'gradient_boosting': {
                'model': GradientBoostingRegressor(n_estimators=100, max_depth=6, random_state=42),
                'params': {
                    'n_estimators': [50, 100, 150],
                    'max_depth': [3, 6, 9],
                    'learning_rate': [0.01, 0.1, 0.2]
                }
            },
            'linear_regression': {
                'model': LinearRegression(),
                'params': {}
            }
        }
    
    trained_models = {}
    
    for model_name, config in model_configs.items():
        logger.info(f"Treinando modelo: {model_name}")
        
        # Normalização
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        
        # Modelo base
        base_model = config['model']
        
        # Grid search se houver parâmetros
        if config['params']:
            # Time series split para validação cruzada
            tscv = TimeSeriesSplit(n_splits=3)
            
            grid_search = GridSearchCV(
                base_model,
                config['params'],
                cv=tscv,
                scoring='neg_mean_absolute_error',
                n_jobs=-1
            )
            
            grid_search.fit(X_train_scaled, y_train)
            best_model = grid_search.best_estimator_
            
            logger.info(f"Melhores parâmetros para {model_name}: {grid_search.best_params_}")
        else:
            best_model = base_model
            best_model.fit(X_train_scaled, y_train)
        
        # Métricas de treinamento
        y_train_pred = best_model.predict(X_train_scaled)
        
        train_metrics = {
            'mae': mean_absolute_error(y_train, y_train_pred),
            'rmse': np.sqrt(mean_squared_error(y_train, y_train_pred)),
            'r2': r2_score(y_train, y_train_pred),
            'mape': np.mean(np.abs((y_train - y_train_pred) / y_train)) * 100
        }
        
        trained_models[model_name] = (best_model, scaler, train_metrics)
        
        logger.info(f"Modelo {model_name} treinado - MAE: {train_metrics['mae']:.2f}, R²: {train_metrics['r2']:.3f}")
    
    return trained_models

@task(name="evaluate_models")
def evaluate_models(
    trained_models: Dict[str, Tuple[object, object, Dict[str, float]]],
    X_test: pd.DataFrame,
    y_test: pd.Series
) -> Dict[str, Dict[str, float]]:
    """
    Avaliar modelos nos dados de teste.
    
    Args:
        trained_models: Dicionário com modelos treinados
        X_test: Features de teste
        y_test: Target de teste
        
    Returns:
        Dicionário com métricas de avaliação
    """
    logger = get_run_logger()
    logger.info("Avaliando modelos nos dados de teste")
    
    evaluator = ModelEvaluator()
    evaluation_results = {}
    
    for model_name, (model, scaler, train_metrics) in trained_models.items():
        logger.info(f"Avaliando modelo: {model_name}")
        
        # Normalizar dados de teste
        X_test_scaled = scaler.transform(X_test)
        
        # Predições
        y_pred = model.predict(X_test_scaled)
        
        # Métricas de teste
        test_metrics = {
            'mae': mean_absolute_error(y_test, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
            'r2': r2_score(y_test, y_pred),
            'mape': np.mean(np.abs((y_test - y_pred) / y_test)) * 100
        }
        
        # Métricas adicionais
        additional_metrics = evaluator.calculate_forecast_metrics(y_test, y_pred)
        test_metrics.update(additional_metrics)
        
        # Combinar métricas de treino e teste
        evaluation_results[model_name] = {
            'train_mae': train_metrics['mae'],
            'train_rmse': train_metrics['rmse'],
            'train_r2': train_metrics['r2'],
            'train_mape': train_metrics['mape'],
            'test_mae': test_metrics['mae'],
            'test_rmse': test_metrics['rmse'],
            'test_r2': test_metrics['r2'],
            'test_mape': test_metrics['mape'],
            'overfitting_score': abs(train_metrics['mae'] - test_metrics['mae']) / train_metrics['mae']
        }
        
        logger.info(f"Modelo {model_name} - Teste MAE: {test_metrics['mae']:.2f}, R²: {test_metrics['r2']:.3f}")
    
    return evaluation_results

@task(name="select_best_model")
def select_best_model(
    trained_models: Dict[str, Tuple[object, object, Dict[str, float]]],
    evaluation_results: Dict[str, Dict[str, float]],
    selection_criteria: str = 'test_mae'
) -> Tuple[str, object, object, Dict[str, float]]:
    """
    Selecionar o melhor modelo baseado nos critérios de avaliação.
    
    Args:
        trained_models: Dicionário com modelos treinados
        evaluation_results: Resultados da avaliação
        selection_criteria: Critério de seleção
        
    Returns:
        Tuple com nome, modelo, scaler e métricas do melhor modelo
    """
    logger = get_run_logger()
    logger.info(f"Selecionando melhor modelo baseado em: {selection_criteria}")
    
    # Encontrar melhor modelo
    if selection_criteria in ['test_mae', 'test_rmse', 'test_mape', 'overfitting_score']:
        best_model_name = min(evaluation_results.keys(), 
                             key=lambda x: evaluation_results[x][selection_criteria])
    else:  # Para R² queremos o maior valor
        best_model_name = max(evaluation_results.keys(), 
                             key=lambda x: evaluation_results[x][selection_criteria])
    
    best_model, best_scaler, _ = trained_models[best_model_name]
    best_metrics = evaluation_results[best_model_name]
    
    logger.info(f"Melhor modelo selecionado: {best_model_name} com {selection_criteria}: {best_metrics[selection_criteria]:.3f}")
    
    return best_model_name, best_model, best_scaler, best_metrics

@task(name="save_production_model")
def save_production_model(
    model_name: str,
    model: object,
    scaler: object,
    metrics: Dict[str, float],
    feature_columns: List[str],
    model_version: str = None
) -> str:
    """
    Salvar modelo de produção.
    
    Args:
        model_name: Nome do modelo
        model: Modelo treinado
        scaler: Scaler usado
        metrics: Métricas do modelo
        feature_columns: Lista de features
        model_version: Versão do modelo
        
    Returns:
        Caminho do modelo salvo
    """
    logger = get_run_logger()
    
    if model_version is None:
        model_version = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Criar diretório de modelos
    models_dir = Path("models/production")
    models_dir.mkdir(parents=True, exist_ok=True)
    
    # Nome do arquivo
    model_filename = f"production_model_{model_name}_{model_version}.joblib"
    model_path = models_dir / model_filename
    
    # Artefatos do modelo
    model_artifacts = {
        'model': model,
        'scaler': scaler,
        'model_name': model_name,
        'metrics': metrics,
        'feature_columns': feature_columns,
        'version': model_version,
        'created_at': datetime.now(),
        'model_type': 'production_forecast'
    }
    
    # Salvar modelo
    joblib.dump(model_artifacts, model_path)
    
    # Salvar metadados separadamente
    metadata = {
        'model_name': model_name,
        'version': model_version,
        'metrics': metrics,
        'feature_count': len(feature_columns),
        'created_at': datetime.now().isoformat(),
        'model_path': str(model_path)
    }
    
    metadata_path = models_dir / f"metadata_{model_name}_{model_version}.json"
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    logger.info(f"Modelo de produção salvo em: {model_path}")
    
    return str(model_path)

@flow(
    name="training_pipeline",
    description="Pipeline completo de treinamento de modelos ML",
    task_runner=SequentialTaskRunner()
)
def training_flow(
    municipio_ids: List[int] = None,
    especialidade_ids: List[int] = None,
    training_period_days: int = 730,
    model_configs: Dict[str, Dict] = None,
    selection_criteria: str = 'test_mae'
) -> Dict:
    """
    Flow principal de treinamento de modelos.
    
    Args:
        municipio_ids: Lista de IDs de municípios
        especialidade_ids: Lista de IDs de especialidades
        training_period_days: Período de dados para treinamento
        model_configs: Configurações dos modelos
        selection_criteria: Critério de seleção do melhor modelo
        
    Returns:
        Dicionário com resultados do treinamento
    """
    logger = get_run_logger()
    logger.info("Iniciando pipeline de treinamento de modelos")
    
    # Parâmetros padrão
    if municipio_ids is None:
        municipio_ids = [1, 2, 3]  # IDs padrão
    if especialidade_ids is None:
        especialidade_ids = [1, 2, 3, 4]  # IDs padrão
    
    # Definir período de treinamento
    end_date = datetime.now()
    start_date = end_date - timedelta(days=training_period_days)
    
    # 1. Carregar dados de treinamento
    training_data = load_training_data(municipio_ids, especialidade_ids, start_date, end_date)
    
    # 2. Validar qualidade dos dados
    quality_metrics = validate_data_quality(training_data)
    
    # 3. Preparar features
    featured_data, feature_columns = prepare_training_features(training_data)
    
    # 4. Dividir dados
    X_train, X_test, y_train, y_test = split_training_data(featured_data, feature_columns)
    
    # 5. Treinar múltiplos modelos
    trained_models = train_multiple_models(X_train, y_train, model_configs)
    
    # 6. Avaliar modelos
    evaluation_results = evaluate_models(trained_models, X_test, y_test)
    
    # 7. Selecionar melhor modelo
    best_model_name, best_model, best_scaler, best_metrics = select_best_model(
        trained_models, evaluation_results, selection_criteria
    )
    
    # 8. Salvar modelo de produção
    model_path = save_production_model(
        best_model_name, best_model, best_scaler, best_metrics, feature_columns
    )
    
    # 9. Criar artefatos de relatório
    create_training_artifacts(evaluation_results, quality_metrics, best_model_name, best_metrics)
    
    # Resultado final
    result = {
        'best_model': best_model_name,
        'model_path': model_path,
        'best_metrics': best_metrics,
        'all_models_evaluation': evaluation_results,
        'data_quality': quality_metrics,
        'training_period': {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'days': training_period_days
        },
        'feature_count': len(feature_columns),
        'training_samples': len(X_train),
        'test_samples': len(X_test),
        'execution_time': datetime.now()
    }
    
    logger.info(f"Pipeline de treinamento concluído - Melhor modelo: {best_model_name}")
    return result

def generate_training_mock_data(
    municipio_ids: List[int],
    especialidade_ids: List[int],
    start_date: datetime,
    end_date: datetime
) -> pd.DataFrame:
    """
    Gerar dados simulados para treinamento.
    """
    all_data = []
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    for municipio_id in municipio_ids:
        for especialidade_id in especialidade_ids:
            # Padrões específicos por município/especialidade
            base_queue = 50 + municipio_id * 10 + especialidade_id * 5
            
            # Padrões sazonais
            seasonal = 15 * np.sin(2 * np.pi * np.arange(len(dates)) / 365)
            weekly = 8 * np.sin(2 * np.pi * np.arange(len(dates)) / 7)
            noise = np.random.normal(0, 3, len(dates))
            
            fila_total = base_queue + seasonal + weekly + noise
            fila_total = np.maximum(0, fila_total)
            
            for i, date in enumerate(dates):
                all_data.append({
                    'data': date,
                    'fila_total': fila_total[i],
                    'novos_pacientes': np.random.poisson(10),
                    'atendimentos_realizados': np.random.poisson(8),
                    'tempo_espera_medio': 8 + np.random.exponential(3),
                    'municipio_id': municipio_id,
                    'especialidade_id': especialidade_id
                })
    
    return pd.DataFrame(all_data)

def create_training_artifacts(
    evaluation_results: Dict[str, Dict[str, float]],
    quality_metrics: Dict[str, Any],
    best_model_name: str,
    best_metrics: Dict[str, float]
):
    """
    Criar artefatos de relatório do treinamento.
    """
    # Tabela de comparação de modelos
    comparison_data = []
    for model_name, metrics in evaluation_results.items():
        comparison_data.append({
            'Modelo': model_name,
            'MAE Treino': f"{metrics['train_mae']:.2f}",
            'MAE Teste': f"{metrics['test_mae']:.2f}",
            'R² Teste': f"{metrics['test_r2']:.3f}",
            'MAPE Teste': f"{metrics['test_mape']:.1f}%",
            'Overfitting': f"{metrics['overfitting_score']:.3f}"
        })
    
    create_table_artifact(
        key="model-comparison",
        table=comparison_data,
        description="Comparação de performance entre modelos"
    )
    
    # Relatório detalhado
    report = f"""
# Relatório de Treinamento de Modelos

## Resumo Executivo
- **Melhor Modelo**: {best_model_name}
- **MAE de Teste**: {best_metrics['test_mae']:.2f}
- **R² de Teste**: {best_metrics['test_r2']:.3f}
- **MAPE de Teste**: {best_metrics['test_mape']:.1f}%

## Qualidade dos Dados
- **Total de Registros**: {quality_metrics['total_records']:,}
- **Completude**: {quality_metrics['data_completeness']:.1f}%
- **Score de Qualidade**: {quality_metrics['overall_quality_score']:.2f}
- **Municípios**: {quality_metrics['municipalities']}
- **Especialidades**: {quality_metrics['specialties']}
- **Período**: {quality_metrics['date_range']['start']} a {quality_metrics['date_range']['end']}

## Performance dos Modelos
"""
    
    for model_name, metrics in evaluation_results.items():
        status = "🏆 MELHOR" if model_name == best_model_name else "📊"
        report += f"""
### {status} {model_name.replace('_', ' ').title()}
- **MAE**: {metrics['test_mae']:.2f} (treino: {metrics['train_mae']:.2f})
- **RMSE**: {metrics['test_rmse']:.2f}
- **R²**: {metrics['test_r2']:.3f}
- **MAPE**: {metrics['test_mape']:.1f}%
- **Overfitting Score**: {metrics['overfitting_score']:.3f}

"""
    
    report += f"""
## Recomendações
- {'✅ Modelo pronto para produção' if best_metrics['test_mape'] < 20 else '⚠️ Considerar mais dados ou features'}
- {'✅ Baixo overfitting' if best_metrics['overfitting_score'] < 0.1 else '⚠️ Possível overfitting detectado'}
- Monitorar performance em produção
- Retreinar modelo mensalmente
"""
    
    create_markdown_artifact(
        key="training-report",
        markdown=report,
        description="Relatório completo do treinamento de modelos"
    )

if __name__ == "__main__":
    # Exemplo de execução
    result = training_flow(
        municipio_ids=[1, 2, 3],
        especialidade_ids=[1, 2, 3, 4],
        training_period_days=730,
        selection_criteria='test_mae'
    )
    print(f"Treinamento concluído - Melhor modelo: {result['best_model']}")