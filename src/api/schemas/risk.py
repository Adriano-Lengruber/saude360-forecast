# =============================================================================
# SAÚDE360 FORECAST - RISK SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from enum import Enum

from .base import BaseResponse
from src.database.models.fact_models import RiscoNivel

class RiskAnalysisRequest(BaseModel):
    """Request model for risk analysis."""
    municipio_id: int = Field(..., description="ID do município")
    medicamento_id: Optional[int] = Field(None, description="ID do medicamento específico")
    data_inicio: date = Field(..., description="Data de início da análise")
    data_fim: date = Field(..., description="Data de fim da análise")
    nivel_risco_minimo: Optional[RiscoNivel] = Field(RiscoNivel.BAIXO, description="Nível mínimo de risco")

class RiskResponse(BaseModel):
    """Response model for risk analysis results."""
    municipio_id: int
    municipio_nome: str
    medicamento_id: int
    medicamento_nome: str
    data_semana: date
    risco_shortage: RiscoNivel
    probabilidade_shortage: float
    dias_estoque_previsto: Optional[int]
    demanda_prevista: Optional[int]
    estoque_atual: Optional[int]
    eventos_anvisa_ativos: int
    acoes_recomendadas: Optional[List[str]]
    modelo_usado: str
    confianca: float
    data_geracao: datetime

class RiskSummary(BaseResponse):
    """Summary model for risk analysis results."""
    total_medicamentos: int
    medicamentos_risco_critico: int
    medicamentos_risco_alto: int
    medicamentos_risco_medio: int
    medicamentos_risco_baixo: int
    periodo_inicio: date
    periodo_fim: date
    riscos: List[RiskResponse]