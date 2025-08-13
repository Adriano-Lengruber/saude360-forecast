# =============================================================================
# SAÚDE360 FORECAST - SIMULATION SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field
from typing import Dict, Any
from datetime import date

from .base import BaseResponse

class SimulationRequest(BaseModel):
    """Request model for what-if simulation."""
    municipio_id: int = Field(..., description="ID do município")
    especialidade_id: int = Field(..., description="ID da especialidade")
    cenario: Dict[str, Any] = Field(..., description="Parâmetros do cenário")
    data_inicio: date = Field(..., description="Data de início da simulação")
    data_fim: date = Field(..., description="Data de fim da simulação")

class SimulationResponse(BaseResponse):
    """Response model for simulation results."""
    cenario_id: str
    resultados: Dict[str, Any]
    metricas: Dict[str, float]
    comparacao_baseline: Dict[str, float]