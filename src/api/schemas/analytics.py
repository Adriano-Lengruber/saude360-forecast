# =============================================================================
# SAÚDE360 FORECAST - ANALYTICS SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import date, datetime

from .base import BaseResponse

class AnalyticsRequest(BaseModel):
    """Request model for analytics queries."""
    municipio_ids: Optional[List[int]] = Field(None, description="IDs dos municípios")
    especialidade_ids: Optional[List[int]] = Field(None, description="IDs das especialidades")
    data_inicio: date = Field(..., description="Data de início")
    data_fim: date = Field(..., description="Data de fim")
    metricas: List[str] = Field(["fila_media", "tempo_espera"], description="Métricas desejadas")
    agrupamento: str = Field("diario", description="Agrupamento temporal")

class MetricaResponse(BaseModel):
    """Response model for metric data."""
    data: date
    municipio_id: Optional[int]
    especialidade_id: Optional[int]
    metricas: Dict[str, float]

class DashboardResponse(BaseResponse):
    """Response model for dashboard data."""
    resumo: Dict[str, Any]
    tendencias: List[Dict[str, Any]]
    alertas: List[Dict[str, Any]]
    kpis: Dict[str, float]
    ultima_atualizacao: datetime