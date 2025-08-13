"""Modelos Pydantic para endpoints de previsão.

Este módulo define os modelos de dados para requisições e respostas
dos endpoints de previsão de filas do SUS e desabastecimento de medicamentos.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel
from enum import Enum


class ForecastType(str, Enum):
    """Tipos de previsão disponíveis."""
    QUEUE = "queue"
    SHORTAGE = "shortage"


class RegionType(str, Enum):
    """Tipos de região para previsão."""
    STATE = "state"
    CITY = "city"
    HEALTH_REGION = "health_region"


class ForecastRequest(BaseModel):
    """Modelo para requisição de previsão."""
    forecast_type: ForecastType
    region_type: RegionType
    region_code: str
    start_date: date
    end_date: date
    specialty: Optional[str] = None
    medication_code: Optional[str] = None
    confidence_level: float = 0.95
    include_historical: bool = True


class ForecastPoint(BaseModel):
    """Ponto individual de previsão."""
    date: date
    predicted_value: float
    lower_bound: float
    upper_bound: float
    confidence_level: float


class HistoricalPoint(BaseModel):
    """Ponto de dados históricos."""
    date: date
    actual_value: float


class ModelMetrics(BaseModel):
    """Métricas do modelo de previsão."""
    mae: float
    rmse: float
    mape: float
    r2_score: float
    model_name: str
    training_date: datetime


class ForecastResponse(BaseModel):
    """Modelo para resposta de previsão."""
    request_id: str
    forecast_type: ForecastType
    region_info: Dict[str, Any]
    forecast_data: List[ForecastPoint]
    historical_data: Optional[List[HistoricalPoint]] = None
    model_metrics: ModelMetrics
    generated_at: datetime
    metadata: Dict[str, Any] = {}


class ForecastBatchRequest(BaseModel):
    """Modelo para requisição de previsão em lote."""
    requests: List[ForecastRequest]
    batch_name: Optional[str] = None
    priority: int = 1


class ForecastBatch(BaseModel):
    """Modelo para resposta de previsão em lote."""
    batch_id: str
    batch_name: Optional[str] = None
    responses: List[ForecastResponse]
    summary: Dict[str, Any]
    created_at: datetime
    completed_at: Optional[datetime] = None