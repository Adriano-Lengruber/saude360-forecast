# =============================================================================
# SAÚDE360 FORECAST - ML MODELS
# =============================================================================

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Enum, ForeignKey, Numeric, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.database.config import Base
import enum


class ModeloTipo(enum.Enum):
    """Enum for model types."""
    FORECAST_FILA = "FORECAST_FILA"
    SHORTAGE_RISK = "SHORTAGE_RISK"
    DEMAND_PREDICTION = "DEMAND_PREDICTION"
    CORRELATION_ANALYSIS = "CORRELATION_ANALYSIS"
    ANOMALY_DETECTION = "ANOMALY_DETECTION"


class ModeloStatus(enum.Enum):
    """Enum for model status."""
    TRAINING = "TRAINING"
    VALIDATION = "VALIDATION"
    PRODUCTION = "PRODUCTION"
    DEPRECATED = "DEPRECATED"
    FAILED = "FAILED"


class ExperimentoStatus(enum.Enum):
    """Enum for experiment status."""
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class MLModelo(Base):
    """Table for ML model metadata."""
    __tablename__ = "ml_modelo"
    __table_args__ = {'schema': 'ml_models'}

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False, index=True)
    tipo = Column(Enum(ModeloTipo), nullable=False, index=True)
    versao = Column(String(50), nullable=False)
    status = Column(Enum(ModeloStatus), nullable=False, index=True)
    
    # Model details
    algoritmo = Column(String(100), nullable=False)  # LightGBM, Prophet, ARIMA, etc
    framework = Column(String(50))  # scikit-learn, statsmodels, etc
    descricao = Column(Text)
    
    # Performance metrics
    mae = Column(Numeric(10, 4))  # Mean Absolute Error
    mse = Column(Numeric(10, 4))  # Mean Squared Error
    rmse = Column(Numeric(10, 4))  # Root Mean Squared Error
    mape = Column(Numeric(5, 2))  # Mean Absolute Percentage Error
    r2_score = Column(Numeric(5, 4))  # R-squared
    
    # Model artifacts
    mlflow_run_id = Column(String(100), unique=True)
    model_path = Column(String(500))  # Path to model file
    model_size_mb = Column(Numeric(10, 2))
    
    # Training details
    features_utilizadas = Column(JSON)  # List of feature names
    hiperparametros = Column(JSON)  # Model hyperparameters
    dataset_treino_inicio = Column(Date)
    dataset_treino_fim = Column(Date)
    dataset_validacao_inicio = Column(Date)
    dataset_validacao_fim = Column(Date)
    
    # Deployment info
    data_deploy = Column(DateTime(timezone=True))
    data_deprecacao = Column(DateTime(timezone=True))
    ambiente = Column(String(20), default="development")  # development, staging, production
    
    # Metadata
    criado_por = Column(String(100))
    observacoes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<MLModelo(id={self.id}, nome='{self.nome}', versao='{self.versao}', status='{self.status}')>"


class MLExperimento(Base):
    """Table for ML experiments."""
    __tablename__ = "ml_experimento"
    __table_args__ = {'schema': 'ml_models'}

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False, index=True)
    tipo_modelo = Column(Enum(ModeloTipo), nullable=False, index=True)
    status = Column(Enum(ExperimentoStatus), nullable=False, index=True)
    
    # Experiment details
    objetivo = Column(Text)
    hipotese = Column(Text)
    metodologia = Column(Text)
    
    # MLflow integration
    mlflow_experiment_id = Column(String(100), unique=True)
    mlflow_run_id = Column(String(100))
    
    # Dataset info
    dataset_path = Column(String(500))
    dataset_size_mb = Column(Numeric(10, 2))
    num_samples_treino = Column(Integer)
    num_samples_validacao = Column(Integer)
    num_samples_teste = Column(Integer)
    
    # Experiment configuration
    configuracao = Column(JSON)  # Experiment parameters
    features_selecionadas = Column(JSON)  # Selected features
    algoritmos_testados = Column(JSON)  # List of algorithms tested
    
    # Results
    melhor_modelo_id = Column(Integer, ForeignKey("ml_models.ml_modelo.id"))
    resultados = Column(JSON)  # Experiment results summary
    metricas_comparacao = Column(JSON)  # Comparison metrics
    
    # Timing
    data_inicio = Column(DateTime(timezone=True))
    data_fim = Column(DateTime(timezone=True))
    duracao_minutos = Column(Integer)
    
    # Metadata
    executado_por = Column(String(100))
    observacoes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    melhor_modelo = relationship("MLModelo", foreign_keys=[melhor_modelo_id])

    def __repr__(self):
        return f"<MLExperimento(id={self.id}, nome='{self.nome}', status='{self.status}')>"


class MLMetrica(Base):
    """Table for detailed ML model metrics."""
    __tablename__ = "ml_metrica"
    __table_args__ = {'schema': 'ml_models'}

    id = Column(Integer, primary_key=True, index=True)
    modelo_id = Column(Integer, ForeignKey("ml_models.ml_modelo.id"), nullable=False, index=True)
    experimento_id = Column(Integer, ForeignKey("ml_models.ml_experimento.id"), index=True)
    
    # Metric details
    nome_metrica = Column(String(100), nullable=False, index=True)
    valor = Column(Numeric(15, 6), nullable=False)
    dataset_tipo = Column(String(20), nullable=False)  # train, validation, test
    
    # Context
    municipio_id = Column(Integer, ForeignKey("dim_municipio.id"), index=True)
    especialidade_id = Column(Integer, ForeignKey("dim_especialidade.id"), index=True)
    medicamento_id = Column(Integer, ForeignKey("dim_medicamento.id"), index=True)
    
    # Time context
    data_referencia = Column(Date)
    periodo_avaliacao = Column(String(50))  # daily, weekly, monthly
    
    # Additional metadata
    configuracao = Column(JSON)  # Metric-specific configuration
    observacoes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    modelo = relationship("MLModelo")
    experimento = relationship("MLExperimento")
    municipio = relationship("DimMunicipio")
    especialidade = relationship("DimEspecialidade")
    medicamento = relationship("DimMedicamento")

    def __repr__(self):
        return f"<MLMetrica(id={self.id}, modelo_id={self.modelo_id}, metrica='{self.nome_metrica}', valor={self.valor})>"


class MLPipeline(Base):
    """Table for ML pipeline executions."""
    __tablename__ = "ml_pipeline"
    __table_args__ = {'schema': 'ml_models'}

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False, index=True)
    tipo = Column(String(50), nullable=False, index=True)  # training, inference, evaluation
    status = Column(String(20), nullable=False, index=True)  # running, completed, failed
    
    # Pipeline details
    prefect_flow_run_id = Column(String(100), unique=True)
    modelo_id = Column(Integer, ForeignKey("ml_models.ml_modelo.id"), index=True)
    
    # Execution details
    data_inicio = Column(DateTime(timezone=True))
    data_fim = Column(DateTime(timezone=True))
    duracao_segundos = Column(Integer)
    
    # Input/Output
    parametros_entrada = Column(JSON)
    resultados = Column(JSON)
    logs_path = Column(String(500))
    
    # Error handling
    erro_mensagem = Column(Text)
    stack_trace = Column(Text)
    
    # Resource usage
    cpu_usage_percent = Column(Numeric(5, 2))
    memory_usage_mb = Column(Numeric(10, 2))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    modelo = relationship("MLModelo")

    def __repr__(self):
        return f"<MLPipeline(id={self.id}, nome='{self.nome}', status='{self.status}')>"