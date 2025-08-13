# =============================================================================
# SAÚDE360 FORECAST - FORECAST SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from enum import Enum

from .base import BaseResponse

class ForecastHorizon(str, Enum):
    """Forecast horizon enum."""
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"

class ForecastModel(str, Enum):
    """Available forecast models."""
    ARIMA = "arima"
    PROPHET = "prophet"
    LSTM = "lstm"
    ENSEMBLE = "ensemble"

class ForecastRequest(BaseModel):
    """Request model for forecast generation."""
    municipio_id: int = Field(..., description="ID do município")
    especialidade_id: int = Field(..., description="ID da especialidade")
    horizonte: ForecastHorizon = Field(..., description="Horizonte de previsão")
    periodos: int = Field(..., ge=1, le=52, description="Número de períodos a prever")
    modelo: Optional[ForecastModel] = Field(ForecastModel.ENSEMBLE, description="Modelo de previsão")
    incluir_intervalos: bool = Field(True, description="Incluir intervalos de confiança")
    incluir_componentes: bool = Field(False, description="Incluir componentes da previsão")
    parametros_extras: Optional[Dict[str, Any]] = Field(None, description="Parâmetros adicionais")
    
    @validator('periodos')
    def validate_periodos(cls, v, values):
        horizonte = values.get('horizonte')
        if horizonte == ForecastHorizon.WEEKLY and v > 52:
            raise ValueError('Máximo 52 semanas para previsão semanal')
        elif horizonte == ForecastHorizon.MONTHLY and v > 24:
            raise ValueError('Máximo 24 meses para previsão mensal')
        elif horizonte == ForecastHorizon.QUARTERLY and v > 8:
            raise ValueError('Máximo 8 trimestres para previsão trimestral')
        return v

class ForecastPoint(BaseModel):
    """Individual forecast point."""
    data: date = Field(..., description="Data da previsão")
    valor_previsto: float = Field(..., description="Valor previsto")
    limite_inferior: Optional[float] = Field(None, description="Limite inferior do intervalo")
    limite_superior: Optional[float] = Field(None, description="Limite superior do intervalo")
    confianca: float = Field(..., ge=0, le=1, description="Nível de confiança")

class ForecastComponents(BaseModel):
    """Forecast components breakdown."""
    tendencia: Optional[List[float]] = Field(None, description="Componente de tendência")
    sazonalidade: Optional[List[float]] = Field(None, description="Componente sazonal")
    residuo: Optional[List[float]] = Field(None, description="Componente residual")
    eventos: Optional[List[float]] = Field(None, description="Impacto de eventos")

class ForecastMetrics(BaseModel):
    """Forecast quality metrics."""
    mae: float = Field(..., description="Mean Absolute Error")
    mape: float = Field(..., description="Mean Absolute Percentage Error")
    rmse: float = Field(..., description="Root Mean Square Error")
    r2: float = Field(..., description="R-squared")
    aic: Optional[float] = Field(None, description="Akaike Information Criterion")
    bic: Optional[float] = Field(None, description="Bayesian Information Criterion")

class ForecastResponse(BaseResponse):
    """Response model for forecast results."""
    forecast_id: str = Field(..., description="ID único da previsão")
    municipio_id: int = Field(..., description="ID do município")
    especialidade_id: int = Field(..., description="ID da especialidade")
    modelo_usado: ForecastModel = Field(..., description="Modelo utilizado")
    horizonte: ForecastHorizon = Field(..., description="Horizonte da previsão")
    previsoes: List[ForecastPoint] = Field(..., description="Pontos de previsão")
    componentes: Optional[ForecastComponents] = Field(None, description="Componentes da previsão")
    metricas: ForecastMetrics = Field(..., description="Métricas de qualidade")
    dados_historicos: Optional[List[Dict[str, Any]]] = Field(None, description="Dados históricos usados")
    parametros_modelo: Dict[str, Any] = Field(..., description="Parâmetros do modelo")
    data_geracao: datetime = Field(default_factory=datetime.now, description="Data de geração")
    valido_ate: datetime = Field(..., description="Validade da previsão")

class ForecastHistory(BaseModel):
    """Historical forecast record."""
    forecast_id: str = Field(..., description="ID da previsão")
    data_geracao: datetime = Field(..., description="Data de geração")
    modelo_usado: ForecastModel = Field(..., description="Modelo utilizado")
    horizonte: ForecastHorizon = Field(..., description="Horizonte")
    periodos: int = Field(..., description="Número de períodos")
    acuracia_realizada: Optional[float] = Field(None, description="Acurácia realizada")
    status: str = Field(..., description="Status da previsão")

class ForecastComparison(BaseModel):
    """Comparison between forecasts."""
    forecast_ids: List[str] = Field(..., description="IDs das previsões comparadas")
    metricas_comparacao: Dict[str, Dict[str, float]] = Field(..., description="Métricas de comparação")
    melhor_modelo: ForecastModel = Field(..., description="Melhor modelo identificado")
    recomendacao: str = Field(..., description="Recomendação baseada na comparação")

class ForecastBatch(BaseModel):
    """Batch forecast request."""
    requests: List[ForecastRequest] = Field(..., max_items=50, description="Lista de requisições")
    prioridade: int = Field(1, ge=1, le=5, description="Prioridade do batch")
    callback_url: Optional[str] = Field(None, description="URL para callback")

class ForecastBatchResponse(BaseResponse):
    """Batch forecast response."""
    batch_id: str = Field(..., description="ID do batch")
    total_requests: int = Field(..., description="Total de requisições")
    status: str = Field(..., description="Status do batch")
    estimativa_conclusao: Optional[str] = Field(None, description="Estimativa de conclusão")
    resultados_parciais: Optional[List[ForecastResponse]] = Field(None, description="Resultados parciais")