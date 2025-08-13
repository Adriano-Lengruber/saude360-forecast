# Guia de Desenvolvimento - Saúde360 Forecast

## 📋 Índice

1. [Configuração do Ambiente](#configuração-do-ambiente)
2. [Estrutura do Projeto](#estrutura-do-projeto)
3. [Padrões de Desenvolvimento](#padrões-de-desenvolvimento)
4. [Testes](#testes)
5. [Pipelines de Dados](#pipelines-de-dados)
6. [Modelos de Machine Learning](#modelos-de-machine-learning)
7. [API Development](#api-development)
8. [Frontend Development](#frontend-development)
9. [Deploy e DevOps](#deploy-e-devops)
10. [Contribuindo](#contribuindo)

## 🚀 Configuração do Ambiente

### Pré-requisitos

- **Python 3.11+**
- **Docker** e **Docker Compose**
- **Git**
- **Make** (opcional, mas recomendado)
- **Node.js 18+** (para ferramentas de documentação)

### Setup Inicial

```bash
# 1. Clone o repositório
git clone https://github.com/username/saude360-forecast.git
cd saude360-forecast

# 2. Crie e ative ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# 3. Instale dependências de desenvolvimento
pip install -r requirements-dev.txt

# 4. Configure pre-commit hooks
pre-commit install

# 5. Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# 6. Inicie serviços com Docker
docker compose up -d

# 7. Execute migrações e seed inicial
make setup
```

### Variáveis de Ambiente

```bash
# .env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/saude360
TIMESCALE_URL=postgresql://postgres:password@localhost:5432/saude360

# API
API_HOST=0.0.0.0
API_PORT=8000
API_SECRET_KEY=your-secret-key-here
API_CORS_ORIGINS=["http://localhost:8501"]

# MLflow
MLFLOW_TRACKING_URI=http://localhost:5000
MLFLOW_ARTIFACT_ROOT=./mlruns

# Prefect
PREFECT_API_URL=http://localhost:4200/api

# Streamlit
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# External APIs (se necessário)
ANVISA_API_KEY=optional
SNGPC_API_KEY=optional
```

## 📁 Estrutura do Projeto

```
saude360-forecast/
├── .github/
│   ├── workflows/          # GitHub Actions CI/CD
│   ├── ISSUE_TEMPLATE/     # Templates de issues
│   └── PULL_REQUEST_TEMPLATE.md
├── data/
│   ├── raw/               # Dados brutos (versionados com DVC)
│   ├── processed/         # Dados processados
│   ├── features/          # Features engineered
│   └── external/          # Dados externos temporários
├── src/
│   ├── api/               # FastAPI application
│   │   ├── routers/       # API endpoints
│   │   ├── schemas/       # Pydantic models
│   │   ├── dependencies/  # Dependency injection
│   │   └── middleware/    # Custom middleware
│   ├── ingestion/         # Data ingestion modules
│   │   ├── parsers/       # Data parsers por fonte
│   │   ├── validators/    # Validação com Pandera
│   │   └── connectors/    # Conectores para APIs externas
│   ├── processing/        # Data processing
│   │   ├── cleaning/      # Limpeza de dados
│   │   ├── enrichment/    # Enriquecimento (feriados, etc.)
│   │   └── aggregation/   # Agregações temporais
│   ├── features/          # Feature engineering
│   │   ├── temporal/      # Features temporais (lags, rolling)
│   │   ├── categorical/   # Encoding categórico
│   │   └── events/        # Features de eventos
│   ├── models/
│   │   ├── waitlist/      # Modelos de previsão de filas
│   │   ├── shortage/      # Modelos de risco de desabastecimento
│   │   ├── base/          # Classes base para modelos
│   │   └── evaluation/    # Métricas e validação
│   ├── analytics/         # Análises estatísticas
│   │   ├── correlation/   # Correlação cruzada
│   │   ├── causality/     # Testes de Granger
│   │   └── anomalies/     # Detecção de anomalias
│   ├── simulator/         # Simulador what-if
│   ├── database/          # Database models e migrations
│   ├── utils/             # Utilities gerais
│   └── config/            # Configurações
├── pipelines/             # Prefect flows
│   ├── ingestion/         # Pipelines de ingestão
│   ├── training/          # Pipelines de treinamento
│   ├── inference/         # Pipelines de inferência
│   └── monitoring/        # Pipelines de monitoramento
├── ui/                    # Streamlit application
│   ├── pages/             # Páginas da aplicação
│   ├── components/        # Componentes reutilizáveis
│   ├── utils/             # Utilities do frontend
│   └── assets/            # Assets estáticos
├── tests/
│   ├── unit/              # Testes unitários
│   ├── integration/       # Testes de integração
│   ├── e2e/               # Testes end-to-end
│   └── fixtures/          # Fixtures e dados de teste
├── docs/                  # Documentação (MkDocs)
├── notebooks/             # Jupyter notebooks para EDA
├── docker/                # Dockerfiles customizados
├── scripts/               # Scripts utilitários
├── .dvc/                  # Configuração DVC
├── dvc.yaml               # Pipeline DVC
├── docker-compose.yml     # Orquestração de serviços
├── Makefile               # Comandos automatizados
├── pyproject.toml         # Configuração Python
├── requirements.txt       # Dependências de produção
├── requirements-dev.txt   # Dependências de desenvolvimento
└── README.md
```

## 🎯 Padrões de Desenvolvimento

### Padrões de Código

**Formatação e Linting**
```bash
# Executar formatação
make format
# ou manualmente:
black src/ tests/ ui/ pipelines/
isort src/ tests/ ui/ pipelines/
ruff check src/ tests/ ui/ pipelines/ --fix
```

**Configuração no pyproject.toml**
```toml
[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'
extend-exclude = '''
(
  /(
      \.eggs
    | \.git
    | \.hg
    | \.mypy_cache
    | \.tox
    | \.venv
    | _build
    | buck-out
    | build
    | dist
  )/
)
'''

[tool.isort]
profile = "black"
line_length = 88
multi_line_output = 3
include_trailing_comma = true
force_grid_wrap = 0
use_parentheses = true
ensure_newline_before_comments = true

[tool.ruff]
select = ["E", "F", "W", "C90", "I", "N", "UP", "YTT", "S", "BLE", "FBT", "B", "A", "COM", "C4", "DTZ", "T10", "DJ", "EM", "EXE", "FA", "ISC", "ICN", "G", "INP", "PIE", "T20", "PYI", "PT", "Q", "RSE", "RET", "SLF", "SLOT", "SIM", "TID", "TCH", "INT", "ARG", "PTH", "TD", "FIX", "ERA", "PD", "PGH", "PL", "TRY", "FLY", "NPY", "AIR", "PERF", "FURB", "LOG", "RUF"]
ignore = ["E501", "S101", "S311"]
line-length = 88
target-version = "py311"
```

### Padrões de Nomenclatura

**Arquivos e Diretórios**
- `snake_case` para arquivos Python
- `kebab-case` para diretórios quando apropriado
- Nomes descritivos e específicos

**Código Python**
```python
# Classes: PascalCase
class WaitlistPredictor:
    pass

# Funções e variáveis: snake_case
def calculate_forecast_metrics():
    model_performance = {}
    return model_performance

# Constantes: UPPER_SNAKE_CASE
DEFAULT_FORECAST_HORIZON = 12
MAX_RETRY_ATTEMPTS = 3

# Módulos privados: _prefixo
def _internal_helper_function():
    pass
```

### Documentação de Código

**Docstrings (Google Style)**
```python
def predict_waitlist_time(
    municipality: str,
    specialty: str,
    horizon: int = 12,
    confidence_level: float = 0.95
) -> Dict[str, Any]:
    """Prediz tempo de espera para especialidade em município.
    
    Args:
        municipality: Nome do município para previsão
        specialty: Especialidade médica
        horizon: Horizonte de previsão em semanas
        confidence_level: Nível de confiança para intervalos
        
    Returns:
        Dict contendo previsões pontuais e intervalos de confiança
        
    Raises:
        ValueError: Se município ou especialidade não encontrados
        ModelNotFoundError: Se modelo não estiver disponível
        
    Example:
        >>> predict_waitlist_time("Florianópolis", "Cardiologia")
        {
            "predictions": [8.5, 9.2, 10.1],
            "confidence_intervals": {...}
        }
    """
    pass
```

### Logging Estruturado

```python
import structlog
from src.config import settings

# Configuração global
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer() if settings.LOG_FORMAT == "json" else structlog.dev.ConsoleRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

# Uso
logger = structlog.get_logger(__name__)

def process_data(municipality: str):
    logger.info(
        "Starting data processing",
        municipality=municipality,
        process="data_ingestion"
    )
    
    try:
        # Processamento
        result = do_processing()
        logger.info(
            "Data processing completed",
            municipality=municipality,
            records_processed=len(result)
        )
    except Exception as e:
        logger.error(
            "Data processing failed",
            municipality=municipality,
            error=str(e),
            exc_info=True
        )
        raise
```

## 🧪 Testes

### Estrutura de Testes

```python
# tests/unit/models/test_waitlist_predictor.py
import pytest
import pandas as pd
from unittest.mock import Mock, patch
from src.models.waitlist.predictor import WaitlistPredictor

class TestWaitlistPredictor:
    """Testes unitários para WaitlistPredictor."""
    
    @pytest.fixture
    def sample_data(self):
        """Fixture com dados de exemplo."""
        return pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=100, freq='D'),
            'municipality': ['Florianópolis'] * 100,
            'specialty': ['Cardiologia'] * 100,
            'queue_size': range(100, 200),
            'avg_wait_days': range(30, 130)
        })
    
    @pytest.fixture
    def predictor(self):
        """Fixture com instância do preditor."""
        return WaitlistPredictor(
            model_type='lightgbm',
            horizon=12,
            confidence_levels=[0.8, 0.95]
        )
    
    def test_fit_with_valid_data(self, predictor, sample_data):
        """Testa treinamento com dados válidos."""
        predictor.fit(sample_data)
        
        assert predictor.is_fitted
        assert predictor.feature_names_ is not None
        assert len(predictor.feature_names_) > 0
    
    def test_predict_returns_correct_format(self, predictor, sample_data):
        """Testa se previsão retorna formato correto."""
        predictor.fit(sample_data)
        predictions = predictor.predict(horizon=4)
        
        assert isinstance(predictions, dict)
        assert 'point_forecast' in predictions
        assert 'confidence_intervals' in predictions
        assert len(predictions['point_forecast']) == 4
    
    def test_predict_without_fit_raises_error(self, predictor):
        """Testa se previsão sem treinamento gera erro."""
        with pytest.raises(ValueError, match="Model not fitted"):
            predictor.predict()
    
    @patch('src.models.waitlist.predictor.lgb.LGBMRegressor')
    def test_model_parameters_passed_correctly(self, mock_lgb, predictor, sample_data):
        """Testa se parâmetros são passados corretamente para o modelo."""
        predictor.fit(sample_data)
        
        mock_lgb.assert_called_once()
        call_kwargs = mock_lgb.call_args[1]
        assert 'random_state' in call_kwargs
        assert call_kwargs['random_state'] == 42
```

### Testes de Integração

```python
# tests/integration/test_api_endpoints.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.database.connection import get_db
from tests.fixtures.database import test_db_session

# Override dependency
app.dependency_overrides[get_db] = lambda: test_db_session

client = TestClient(app)

class TestWaitlistEndpoints:
    """Testes de integração para endpoints de filas."""
    
    def test_get_forecast_success(self):
        """Testa endpoint de previsão com parâmetros válidos."""
        response = client.get(
            "/api/v1/waitlist/forecast",
            params={
                "uf": "SC",
                "municipio": "Florianópolis",
                "especialidade": "Cardiologia",
                "horizon": 12
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "predictions" in data
        assert "metadata" in data
        assert len(data["predictions"]) == 12
        
        # Validar estrutura de cada previsão
        for pred in data["predictions"]:
            assert "week" in pred
            assert "median_weeks" in pred
            assert "p80_min" in pred
            assert "p80_max" in pred
    
    def test_get_forecast_invalid_uf(self):
        """Testa endpoint com UF inválida."""
        response = client.get(
            "/api/v1/waitlist/forecast",
            params={"uf": "XX", "municipio": "Teste"}
        )
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_get_forecast_missing_required_params(self):
        """Testa endpoint sem parâmetros obrigatórios."""
        response = client.get("/api/v1/waitlist/forecast")
        
        assert response.status_code == 422
        errors = response.json()["detail"]
        assert any(error["loc"] == ["query", "uf"] for error in errors)
```

### Testes de Dados

```python
# tests/unit/ingestion/test_data_validation.py
import pytest
import pandas as pd
import pandera as pa
from src.ingestion.validators.filas_sc import FilasSCSchema

class TestFilasSCValidation:
    """Testes de validação de dados de filas SC."""
    
    def test_valid_data_passes_validation(self):
        """Testa dados válidos passam na validação."""
        valid_data = pd.DataFrame({
            'data_referencia': ['2024-01-01', '2024-01-02'],
            'municipio': ['Florianópolis', 'Joinville'],
            'especialidade': ['Cardiologia', 'Ortopedia'],
            'qtd_aguardando': [150, 200],
            'tempo_medio_dias': [45.5, 60.2]
        })
        
        # Não deve gerar exceção
        validated_data = FilasSCSchema.validate(valid_data)
        assert len(validated_data) == 2
    
    def test_negative_queue_size_fails_validation(self):
        """Testa que quantidade negativa falha na validação."""
        invalid_data = pd.DataFrame({
            'data_referencia': ['2024-01-01'],
            'municipio': ['Florianópolis'],
            'especialidade': ['Cardiologia'],
            'qtd_aguardando': [-10],  # Inválido
            'tempo_medio_dias': [45.5]
        })
        
        with pytest.raises(pa.errors.SchemaError):
            FilasSCSchema.validate(invalid_data)
    
    def test_missing_required_columns_fails_validation(self):
        """Testa que colunas obrigatórias ausentes falham na validação."""
        incomplete_data = pd.DataFrame({
            'data_referencia': ['2024-01-01'],
            'municipio': ['Florianópolis']
            # Faltam colunas obrigatórias
        })
        
        with pytest.raises(pa.errors.SchemaError):
            FilasSCSchema.validate(incomplete_data)
```

### Executando Testes

```bash
# Todos os testes
make test
# ou
pytest

# Testes com cobertura
make test-coverage
# ou
pytest --cov=src --cov-report=html --cov-report=term

# Testes específicos
pytest tests/unit/models/
pytest tests/integration/test_api_endpoints.py::TestWaitlistEndpoints::test_get_forecast_success

# Testes em paralelo
pytest -n auto

# Testes com output detalhado
pytest -v -s
```

## 🔄 Pipelines de Dados

### Estrutura de Pipeline Prefect

```python
# pipelines/ingestion/filas_sc.py
from prefect import flow, task
from prefect.task_runners import SequentialTaskRunner
from typing import Dict, Any
import pandas as pd
from src.ingestion.connectors.filas_sc import FilasSCConnector
from src.ingestion.validators.filas_sc import FilasSCSchema
from src.database.repositories.filas import FilasRepository
from src.utils.logging import get_logger

logger = get_logger(__name__)

@task(name="extract_filas_sc_data", retries=3, retry_delay_seconds=60)
def extract_data() -> pd.DataFrame:
    """Extrai dados de filas do portal SC."""
    logger.info("Starting data extraction from SC portal")
    
    connector = FilasSCConnector()
    raw_data = connector.fetch_latest_data()
    
    logger.info(f"Extracted {len(raw_data)} records")
    return raw_data

@task(name="validate_filas_sc_data")
def validate_data(data: pd.DataFrame) -> pd.DataFrame:
    """Valida dados extraídos."""
    logger.info("Starting data validation")
    
    try:
        validated_data = FilasSCSchema.validate(data)
        logger.info(f"Validation passed for {len(validated_data)} records")
        return validated_data
    except Exception as e:
        logger.error(f"Data validation failed: {e}")
        raise

@task(name="transform_filas_sc_data")
def transform_data(data: pd.DataFrame) -> pd.DataFrame:
    """Transforma e limpa dados."""
    logger.info("Starting data transformation")
    
    # Normalizar nomes de municípios
    data['municipio'] = data['municipio'].str.title().str.strip()
    
    # Converter datas
    data['data_referencia'] = pd.to_datetime(data['data_referencia'])
    
    # Remover outliers extremos
    q99 = data['tempo_medio_dias'].quantile(0.99)
    data = data[data['tempo_medio_dias'] <= q99]
    
    logger.info(f"Transformation completed, {len(data)} records remaining")
    return data

@task(name="load_filas_sc_data")
def load_data(data: pd.DataFrame) -> Dict[str, Any]:
    """Carrega dados no banco."""
    logger.info("Starting data loading")
    
    repository = FilasRepository()
    result = repository.bulk_upsert(data)
    
    logger.info(f"Loaded {result['inserted']} new records, updated {result['updated']}")
    return result

@flow(
    name="ingest_filas_sc",
    task_runner=SequentialTaskRunner(),
    description="Pipeline de ingestão de dados de filas SC"
)
def ingest_filas_sc_flow() -> Dict[str, Any]:
    """Flow principal de ingestão de filas SC."""
    logger.info("Starting Filas SC ingestion flow")
    
    # Extract
    raw_data = extract_data()
    
    # Validate
    validated_data = validate_data(raw_data)
    
    # Transform
    transformed_data = transform_data(validated_data)
    
    # Load
    load_result = load_data(transformed_data)
    
    logger.info("Filas SC ingestion flow completed successfully")
    return load_result

if __name__ == "__main__":
    ingest_filas_sc_flow()
```

### Agendamento de Pipelines

```python
# pipelines/schedules.py
from prefect import serve
from prefect.schedules import CronSchedule
from pipelines.ingestion.filas_sc import ingest_filas_sc_flow
from pipelines.training.waitlist_models import train_waitlist_models_flow
from pipelines.inference.generate_forecasts import generate_forecasts_flow

# Definir agendamentos
schedules = [
    # Ingestão diária às 6h
    {
        "flow": ingest_filas_sc_flow,
        "schedule": CronSchedule(cron="0 6 * * *", timezone="America/Sao_Paulo"),
        "name": "daily-filas-sc-ingestion"
    },
    
    # Treinamento semanal aos domingos às 2h
    {
        "flow": train_waitlist_models_flow,
        "schedule": CronSchedule(cron="0 2 * * 0", timezone="America/Sao_Paulo"),
        "name": "weekly-model-training"
    },
    
    # Geração de previsões diária às 8h
    {
        "flow": generate_forecasts_flow,
        "schedule": CronSchedule(cron="0 8 * * *", timezone="America/Sao_Paulo"),
        "name": "daily-forecast-generation"
    }
]

if __name__ == "__main__":
    serve(*[
        flow.to_deployment(
            name=schedule["name"],
            schedule=schedule["schedule"]
        )
        for schedule in schedules
        for flow in [schedule["flow"]]
    ])
```

## 🤖 Modelos de Machine Learning

### Classe Base para Modelos

```python
# src/models/base/predictor.py
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator
import mlflow
import joblib
from src.utils.logging import get_logger

logger = get_logger(__name__)

class BasePredictor(ABC):
    """Classe base para todos os preditores."""
    
    def __init__(
        self,
        model_name: str,
        model_type: str,
        hyperparameters: Optional[Dict[str, Any]] = None,
        random_state: int = 42
    ):
        self.model_name = model_name
        self.model_type = model_type
        self.hyperparameters = hyperparameters or {}
        self.random_state = random_state
        self.model: Optional[BaseEstimator] = None
        self.is_fitted = False
        self.feature_names_: Optional[List[str]] = None
        self.training_metadata_: Dict[str, Any] = {}
    
    @abstractmethod
    def _create_model(self) -> BaseEstimator:
        """Cria instância do modelo específico."""
        pass
    
    @abstractmethod
    def _prepare_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepara features específicas do modelo."""
        pass
    
    def fit(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        validation_data: Optional[tuple] = None,
        **fit_kwargs
    ) -> 'BasePredictor':
        """Treina o modelo."""
        logger.info(f"Starting training for {self.model_name}")
        
        # Preparar features
        X_processed = self._prepare_features(X)
        self.feature_names_ = list(X_processed.columns)
        
        # Criar modelo
        self.model = self._create_model()
        
        # Treinar com MLflow tracking
        with mlflow.start_run(run_name=f"{self.model_name}_training"):
            # Log parâmetros
            mlflow.log_params(self.hyperparameters)
            mlflow.log_param("model_type", self.model_type)
            mlflow.log_param("n_features", len(self.feature_names_))
            
            # Treinar modelo
            if validation_data:
                X_val, y_val = validation_data
                X_val_processed = self._prepare_features(X_val)
                self.model.fit(
                    X_processed, y,
                    eval_set=[(X_val_processed, y_val)],
                    **fit_kwargs
                )
            else:
                self.model.fit(X_processed, y, **fit_kwargs)
            
            # Avaliar e log métricas
            train_score = self.model.score(X_processed, y)
            mlflow.log_metric("train_score", train_score)
            
            if validation_data:
                val_score = self.model.score(X_val_processed, y_val)
                mlflow.log_metric("val_score", val_score)
            
            # Log modelo
            mlflow.sklearn.log_model(
                self.model,
                "model",
                registered_model_name=self.model_name
            )
        
        self.is_fitted = True
        logger.info(f"Training completed for {self.model_name}")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Gera previsões."""
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        
        X_processed = self._prepare_features(X)
        return self.model.predict(X_processed)
    
    def save(self, filepath: str) -> None:
        """Salva modelo treinado."""
        if not self.is_fitted:
            raise ValueError("Cannot save unfitted model")
        
        model_data = {
            'model': self.model,
            'model_name': self.model_name,
            'model_type': self.model_type,
            'hyperparameters': self.hyperparameters,
            'feature_names_': self.feature_names_,
            'training_metadata_': self.training_metadata_
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str) -> 'BasePredictor':
        """Carrega modelo salvo."""
        model_data = joblib.load(filepath)
        
        instance = cls(
            model_name=model_data['model_name'],
            model_type=model_data['model_type'],
            hyperparameters=model_data['hyperparameters']
        )
        
        instance.model = model_data['model']
        instance.feature_names_ = model_data['feature_names_']
        instance.training_metadata_ = model_data['training_metadata_']
        instance.is_fitted = True
        
        logger.info(f"Model loaded from {filepath}")
        return instance
```

## 🚀 Deploy e DevOps

### Docker Compose para Desenvolvimento

```yaml
# docker-compose.yml
version: '3.8'

services:
  # Banco de dados principal
  postgres:
    image: timescale/timescaledb:latest-pg15
    environment:
      POSTGRES_DB: saude360
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
      POSTGRES_HOST_AUTH_METHOD: trust
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init-db.sql:/docker-entrypoint-initdb.d/init-db.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # MLflow Tracking Server
  mlflow:
    image: python:3.11-slim
    command: >
      bash -c "pip install mlflow psycopg2-binary &&
               mlflow server --host 0.0.0.0 --port 5000 
               --backend-store-uri postgresql://postgres:password@postgres:5432/mlflow 
               --default-artifact-root ./mlruns"
    ports:
      - "5000:5000"
    volumes:
      - mlflow_data:/mlruns
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      MLFLOW_TRACKING_URI: http://localhost:5000

  # Prefect Server
  prefect:
    image: prefecthq/prefect:2.14.9-python3.11
    command: prefect server start --host 0.0.0.0
    ports:
      - "4200:4200"
    environment:
      PREFECT_API_URL: http://localhost:4200/api
      PREFECT_SERVER_API_HOST: 0.0.0.0
    volumes:
      - prefect_data:/root/.prefect

  # API Backend
  api:
    build:
      context: .
      dockerfile: docker/Dockerfile.api
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://postgres:password@postgres:5432/saude360
      MLFLOW_TRACKING_URI: http://mlflow:5000
      PREFECT_API_URL: http://prefect:4200/api
    volumes:
      - ./src:/app/src
      - ./data:/app/data
    depends_on:
      postgres:
        condition: service_healthy
      mlflow:
        condition: service_started
    command: uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

  # Frontend Streamlit
  ui:
    build:
      context: .
      dockerfile: docker/Dockerfile.ui
    ports:
      - "8501:8501"
    environment:
      API_BASE_URL: http://api:8000
    volumes:
      - ./ui:/app/ui
    depends_on:
      - api
    command: streamlit run ui/main.py --server.address 0.0.0.0 --server.port 8501

volumes:
  postgres_data:
  mlflow_data:
  prefect_data:
```

### GitHub Actions CI/CD

```yaml
# .github/workflows/ci.yml
name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

env:
  PYTHON_VERSION: '3.11'
  NODE_VERSION: '18'

jobs:
  lint-and-format:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Cache pip dependencies
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('requirements-dev.txt') }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements-dev.txt
    
    - name: Run Black
      run: black --check src/ tests/ ui/ pipelines/
    
    - name: Run isort
      run: isort --check-only src/ tests/ ui/ pipelines/
    
    - name: Run Ruff
      run: ruff check src/ tests/ ui/ pipelines/
    
    - name: Run MyPy
      run: mypy src/ --ignore-missing-imports

  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: timescale/timescaledb:latest-pg15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_saude360
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Cache pip dependencies
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('requirements-dev.txt') }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements-dev.txt
    
    - name: Run tests with coverage
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test_saude360
      run: |
        pytest --cov=src --cov-report=xml --cov-report=term-missing
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        flags: unittests
        name: codecov-umbrella

  security:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Install safety
      run: pip install safety
    
    - name: Run safety check
      run: safety check --json
    
    - name: Run bandit security linter
      run: |
        pip install bandit
        bandit -r src/ -f json

  build-and-push:
    if: github.ref == 'refs/heads/main'
    needs: [lint-and-format, test, security]
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3
    
    - name: Login to DockerHub
      uses: docker/login-action@v3
      with:
        username: ${{ secrets.DOCKERHUB_USERNAME }}
        password: ${{ secrets.DOCKERHUB_TOKEN }}
    
    - name: Build and push API image
      uses: docker/build-push-action@v5
      with:
        context: .
        file: ./docker/Dockerfile.api
        push: true
        tags: |
          ${{ secrets.DOCKERHUB_USERNAME }}/saude360-api:latest
          ${{ secrets.DOCKERHUB_USERNAME }}/saude360-api:${{ github.sha }}
    
    - name: Build and push UI image
      uses: docker/build-push-action@v5
      with:
        context: .
        file: ./docker/Dockerfile.ui
        push: true
        tags: |
          ${{ secrets.DOCKERHUB_USERNAME }}/saude360-ui:latest
          ${{ secrets.DOCKERHUB_USERNAME }}/saude360-ui:${{ github.sha }}

  deploy:
    if: github.ref == 'refs/heads/main'
    needs: build-and-push
    runs-on: ubuntu-latest
    steps:
    - name: Deploy to production
      run: |
        echo "Deploy step - integrate with your deployment platform"
        # Exemplo: kubectl, terraform, ansible, etc.
```

### Makefile para Automação

```makefile
# Makefile
.PHONY: help install install-dev setup clean test test-coverage lint format docker-build docker-up docker-down

# Variáveis
PYTHON := python3.11
PIP := pip
DOCKER_COMPOSE := docker compose

help: ## Mostra esta mensagem de ajuda
	@echo "Comandos disponíveis:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Instala dependências de produção
	$(PIP) install -r requirements.txt

install-dev: ## Instala dependências de desenvolvimento
	$(PIP) install -r requirements-dev.txt
	$(PIP) install -e .
	pre-commit install

setup: ## Configuração inicial completa
	make install-dev
	make docker-up
	sleep 10
	$(PYTHON) scripts/setup_database.py
	$(PYTHON) scripts/seed_data.py

clean: ## Remove arquivos temporários e cache
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .coverage htmlcov/ .pytest_cache/ dist/ build/

test: ## Executa todos os testes
	pytest -v

test-coverage: ## Executa testes com relatório de cobertura
	pytest --cov=src --cov-report=html --cov-report=term-missing --cov-fail-under=70

test-unit: ## Executa apenas testes unitários
	pytest tests/unit/ -v

test-integration: ## Executa apenas testes de integração
	pytest tests/integration/ -v

lint: ## Executa linting
	black --check src/ tests/ ui/ pipelines/
	isort --check-only src/ tests/ ui/ pipelines/
	ruff check src/ tests/ ui/ pipelines/
	mypy src/ --ignore-missing-imports

format: ## Formata código
	black src/ tests/ ui/ pipelines/
	isort src/ tests/ ui/ pipelines/
	ruff check src/ tests/ ui/ pipelines/ --fix

security: ## Executa verificações de segurança
	safety check
	bandit -r src/

docker-build: ## Constrói imagens Docker
	$(DOCKER_COMPOSE) build

docker-up: ## Inicia serviços Docker
	$(DOCKER_COMPOSE) up -d

docker-down: ## Para serviços Docker
	$(DOCKER_COMPOSE) down

docker-logs: ## Mostra logs dos serviços
	$(DOCKER_COMPOSE) logs -f

docs-serve: ## Serve documentação localmente
	mkdocs serve

docs-build: ## Constrói documentação
	mkdocs build

docs-deploy: ## Deploy documentação para GitHub Pages
	mkdocs gh-deploy

run-api: ## Executa API localmente
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

run-ui: ## Executa UI localmente
	streamlit run ui/main.py --server.address 0.0.0.0 --server.port 8501

run-prefect: ## Inicia servidor Prefect
	prefect server start

run-mlflow: ## Inicia servidor MLflow
	mlflow server --host 0.0.0.0 --port 5000

data-ingest: ## Executa pipeline de ingestão
	$(PYTHON) -m pipelines.ingestion.run_all

model-train: ## Executa treinamento de modelos
	$(PYTHON) -m pipelines.training.run_all

model-predict: ## Gera previsões
	$(PYTHON) -m pipelines.inference.run_all
```

## 🤝 Contribuindo

### Processo de Contribuição

1. **Fork** o repositório
2. **Clone** seu fork localmente
3. **Crie** uma branch para sua feature/bugfix
4. **Desenvolva** seguindo os padrões estabelecidos
5. **Teste** suas mudanças
6. **Commit** com mensagens descritivas
7. **Push** para seu fork
8. **Abra** um Pull Request

### Padrões de Commit

Usamos [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: adiciona endpoint de correlações
fix: corrige validação de dados ANVISA
docs: atualiza guia de desenvolvimento
test: adiciona testes para simulador
refactor: melhora estrutura de pipelines
perf: otimiza queries de previsão
style: aplica formatação Black
ci: atualiza workflow de deploy
```

### Code Review

Todos os PRs passam por code review. Critérios:

- ✅ Testes passando
- ✅ Cobertura mantida (>70%)
- ✅ Linting sem erros
- ✅ Documentação atualizada
- ✅ Performance não degradada
- ✅ Segurança verificada

### Issues e Bug Reports

Use os templates disponíveis:

- 🐛 **Bug Report**: Para reportar problemas
- ✨ **Feature Request**: Para sugerir melhorias
- 📚 **Documentation**: Para melhorias na documentação
- 🔧 **Technical Debt**: Para refatorações

---

**📞 Suporte**

Para dúvidas sobre desenvolvimento:
- 📧 Email: dev@saude360forecast.com
- 💬 Discord: [Link do servidor]
- 📋 Issues: [GitHub Issues](https://github.com/username/saude360-forecast/issues)

**🙏 Agradecimentos**

Obrigado por contribuir para o Saúde360 Forecast! Juntos estamos construindo uma ferramenta que pode impactar positivamente a saúde pública brasileira.