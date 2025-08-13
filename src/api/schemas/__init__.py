# =============================================================================
# SAÚDE360 FORECAST - API SCHEMAS
# =============================================================================

"""Schemas Pydantic para validação de dados da API."""

from .base import BaseResponse, ErrorResponse, PaginatedResponse
from .forecast import ForecastRequest, ForecastResponse, ForecastHistory
from .risk import RiskAnalysisRequest, RiskResponse, RiskSummary
from .simulation import SimulationRequest, SimulationResponse
from .correlation import CorrelationRequest, CorrelationResponse
from .analytics import AnalyticsRequest, MetricaResponse, DashboardResponse

__all__ = [
    # Base schemas
    "BaseResponse",
    "ErrorResponse", 
    "PaginatedResponse",
    
    # Forecast schemas
    "ForecastRequest",
    "ForecastResponse",
    "ForecastHistory",
    
    # Risk schemas
    "RiskAnalysisRequest",
    "RiskResponse",
    "RiskSummary",
    
    # Simulation schemas
    "SimulationRequest",
    "SimulationResponse",
    
    # Correlation schemas
    "CorrelationRequest",
    "CorrelationResponse",
    
    # Analytics schemas
    "AnalyticsRequest",
    "MetricaResponse",
    "DashboardResponse",
]