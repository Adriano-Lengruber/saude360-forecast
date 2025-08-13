# =============================================================================
# SAÚDE360 FORECAST - CORRELATION SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field
from typing import List, Dict
from datetime import date

from .base import BaseResponse

class CorrelationRequest(BaseModel):
    """Request model for correlation analysis."""
    municipio_ids: List[int] = Field(..., description="IDs dos municípios")
    especialidade_ids: List[int] = Field(..., description="IDs das especialidades")
    data_inicio: date = Field(..., description="Data de início")
    data_fim: date = Field(..., description="Data de fim")
    metrica: str = Field("fila_diaria", description="Métrica para análise")

class CorrelationResponse(BaseResponse):
    """Response model for correlation analysis."""
    correlacoes: Dict[str, float]
    matriz_correlacao: List[List[float]]
    insights: List[str]
    significancia: Dict[str, float]