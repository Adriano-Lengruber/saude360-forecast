# =============================================================================
# SAÚDE360 FORECAST - PYTEST CONFIGURATION
# =============================================================================

import pytest
import asyncio
from typing import Generator, AsyncGenerator
from pathlib import Path
import tempfile
import shutil
from unittest.mock import Mock, patch

# FastAPI and database imports
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Application imports
from src.api.main import app
from src.api.database import get_db, Base
from src.ml.models.forecast_models import TimeSeriesForecaster
from src.ml.models.risk_models import RiskAnalyzer

# Test database URL (SQLite in memory)
TEST_DATABASE_URL = "sqlite:///:memory:"

# Create test engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={
        "check_same_thread": False,
    },
    poolclass=StaticPool,
)

# Create test session
TestingSessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=test_engine
)

@pytest.fixture(scope="session")
def event_loop():
    """
    Create an instance of the default event loop for the test session.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """
    Create a fresh database session for each test.
    """
    # Create all tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create session
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=test_engine)

@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """
    Create a test client with database session override.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Clean up
    app.dependency_overrides.clear()

@pytest.fixture(scope="function")
def temp_dir() -> Generator[Path, None, None]:
    """
    Create a temporary directory for tests.
    """
    temp_path = Path(tempfile.mkdtemp())
    try:
        yield temp_path
    finally:
        shutil.rmtree(temp_path, ignore_errors=True)

@pytest.fixture(scope="function")
def sample_data():
    """
    Provide sample data for tests.
    """
    return {
        "municipalities": [
            {
                "id": "1",
                "nome": "São Paulo",
                "estado": "SP",
                "populacao": 12000000,
                "regiao": "Sudeste"
            },
            {
                "id": "2",
                "nome": "Rio de Janeiro",
                "estado": "RJ",
                "populacao": 6700000,
                "regiao": "Sudeste"
            }
        ],
        "specialties": [
            {
                "id": "1",
                "nome": "Cardiologia",
                "categoria": "Clínica",
                "complexidade": "Alta"
            },
            {
                "id": "2",
                "nome": "Pediatria",
                "categoria": "Clínica",
                "complexidade": "Média"
            }
        ],
        "queue_data": [
            {
                "id": "1",
                "municipio_id": "1",
                "especialidade_id": "1",
                "data": "2024-01-01",
                "fila_total": 1500,
                "novos_pacientes": 50,
                "atendimentos": 45,
                "tempo_medio_espera": 30
            },
            {
                "id": "2",
                "municipio_id": "1",
                "especialidade_id": "2",
                "data": "2024-01-01",
                "fila_total": 800,
                "novos_pacientes": 25,
                "atendimentos": 30,
                "tempo_medio_espera": 15
            }
        ]
    }

@pytest.fixture(scope="function")
def mock_ml_models():
    """
    Mock ML models for testing.
    """
    # Mock TimeSeriesForecaster
    mock_forecaster = Mock(spec=TimeSeriesForecaster)
    mock_forecaster.fit.return_value = mock_forecaster
    mock_forecaster.predict.return_value = [100, 105, 110, 115, 120]
    mock_forecaster.predict_with_intervals.return_value = (
        [100, 105, 110, 115, 120],  # predictions
        [90, 95, 100, 105, 110],    # lower bounds
        [110, 115, 120, 125, 130]   # upper bounds
    )
    mock_forecaster.score.return_value = 0.85
    mock_forecaster.get_feature_importance.return_value = {
        'feature_1': 0.4,
        'feature_2': 0.3,
        'feature_3': 0.3
    }
    
    # Mock RiskAnalyzer
    mock_risk_analyzer = Mock(spec=RiskAnalyzer)
    mock_risk_analyzer.fit.return_value = mock_risk_analyzer
    
    return {
        'forecaster': mock_forecaster,
        'risk_analyzer': mock_risk_analyzer
    }

@pytest.fixture(scope="function")
def mock_database_operations():
    """
    Mock database operations for testing.
    """
    with patch('src.api.database.get_db') as mock_get_db:
        mock_session = Mock()
        mock_get_db.return_value = mock_session
        yield mock_session

@pytest.fixture(scope="function")
def mock_external_services():
    """
    Mock external services (MLflow, Prefect, etc.).
    """
    mocks = {}
    
    # Mock MLflow
    with patch('mlflow.start_run') as mock_start_run, \
         patch('mlflow.log_metric') as mock_log_metric, \
         patch('mlflow.log_param') as mock_log_param, \
         patch('mlflow.log_artifact') as mock_log_artifact:
        
        mocks['mlflow'] = {
            'start_run': mock_start_run,
            'log_metric': mock_log_metric,
            'log_param': mock_log_param,
            'log_artifact': mock_log_artifact
        }
    
    # Mock Prefect
    with patch('prefect.flow') as mock_flow, \
         patch('prefect.task') as mock_task:
        
        mocks['prefect'] = {
            'flow': mock_flow,
            'task': mock_task
        }
    
    yield mocks

@pytest.fixture(scope="session")
def test_config():
    """
    Test configuration settings.
    """
    return {
        'DATABASE_URL': TEST_DATABASE_URL,
        'TESTING': True,
        'SECRET_KEY': 'test-secret-key',
        'MLFLOW_TRACKING_URI': 'sqlite:///test_mlflow.db',
        'PREFECT_API_URL': 'http://localhost:4200/api',
        'LOG_LEVEL': 'DEBUG'
    }

@pytest.fixture(autouse=True)
def setup_test_environment(test_config):
    """
    Setup test environment variables.
    """
    import os
    
    # Store original values
    original_values = {}
    for key, value in test_config.items():
        original_values[key] = os.environ.get(key)
        os.environ[key] = str(value)
    
    yield
    
    # Restore original values
    for key, original_value in original_values.items():
        if original_value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original_value

# Pytest configuration
def pytest_configure(config):
    """
    Configure pytest with custom markers.
    """
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "api: mark test as an API test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "ml: mark test as ML-related"
    )
    config.addinivalue_line(
        "markers", "database: mark test as database-related"
    )

# Custom assertions
class CustomAssertions:
    """
    Custom assertion helpers for tests.
    """
    
    @staticmethod
    def assert_response_success(response, expected_status=200):
        """
        Assert that API response is successful.
        """
        assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}: {response.text}"
    
    @staticmethod
    def assert_response_error(response, expected_status=400):
        """
        Assert that API response is an error.
        """
        assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}: {response.text}"
    
    @staticmethod
    def assert_json_structure(data, expected_keys):
        """
        Assert that JSON data has expected structure.
        """
        if isinstance(expected_keys, list):
            assert isinstance(data, list), "Expected list data"
            if data:  # Check first item if list is not empty
                for key in expected_keys:
                    assert key in data[0], f"Key '{key}' not found in data"
        elif isinstance(expected_keys, dict):
            assert isinstance(data, dict), "Expected dict data"
            for key in expected_keys:
                assert key in data, f"Key '{key}' not found in data"
    
    @staticmethod
    def assert_forecast_response(response_data):
        """
        Assert that forecast response has correct structure.
        """
        required_keys = ['predictions', 'confidence_intervals', 'metrics', 'model_info']
        CustomAssertions.assert_json_structure(response_data, required_keys)
        
        # Check predictions structure
        assert isinstance(response_data['predictions'], list)
        assert len(response_data['predictions']) > 0
        
        # Check confidence intervals
        intervals = response_data['confidence_intervals']
        assert 'lower' in intervals and 'upper' in intervals
        assert len(intervals['lower']) == len(response_data['predictions'])
        assert len(intervals['upper']) == len(response_data['predictions'])
    
    @staticmethod
    def assert_risk_response(response_data):
        """
        Assert that risk response has correct structure.
        """
        required_keys = ['risk_level', 'risk_score', 'probability', 'recommendations']
        CustomAssertions.assert_json_structure(response_data, required_keys)
        
        # Check risk level is valid
        valid_levels = ['baixo', 'medio', 'alto', 'critico']
        assert response_data['risk_level'] in valid_levels
        
        # Check scores are in valid range
        assert 0 <= response_data['risk_score'] <= 1
        assert 0 <= response_data['probability'] <= 1

@pytest.fixture
def assert_helper():
    """
    Provide custom assertion helpers.
    """
    return CustomAssertions()

# Async test utilities
@pytest.fixture
def async_client(db_session: Session) -> AsyncGenerator[TestClient, None]:
    """
    Create an async test client.
    """
    async def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()

# Performance testing utilities
@pytest.fixture
def performance_monitor():
    """
    Monitor performance of test operations.
    """
    import time
    
    class PerformanceMonitor:
        def __init__(self):
            self.start_time = None
            self.end_time = None
        
        def start(self):
            self.start_time = time.time()
        
        def stop(self):
            self.end_time = time.time()
        
        @property
        def duration(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return None
        
        def assert_duration_under(self, max_seconds):
            assert self.duration is not None, "Monitor not started/stopped"
            assert self.duration < max_seconds, f"Operation took {self.duration:.2f}s, expected under {max_seconds}s"
    
    return PerformanceMonitor()

# Cleanup utilities
@pytest.fixture(autouse=True)
def cleanup_test_artifacts():
    """
    Clean up test artifacts after each test.
    """
    yield
    
    # Clean up any test files
    test_files = [
        'test_mlflow.db',
        'test_artifacts',
        'test_logs'
    ]
    
    for file_path in test_files:
        path = Path(file_path)
        if path.exists():
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(path, ignore_errors=True)