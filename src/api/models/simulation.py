"""Modelos Pydantic para endpoints de simulação.

Este módulo define os modelos de dados para requisições e respostas
dos endpoints de simulação de cenários de saúde pública.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel
from enum import Enum


class SimulationType(str, Enum):
    """Tipos de simulação disponíveis."""
    CAPACITY_PLANNING = "capacity_planning"
    RESOURCE_ALLOCATION = "resource_allocation"
    EPIDEMIC_MODELING = "epidemic_modeling"
    SUPPLY_CHAIN = "supply_chain"


class ScenarioType(str, Enum):
    """Tipos de cenário para simulação."""
    OPTIMISTIC = "optimistic"
    REALISTIC = "realistic"
    PESSIMISTIC = "pessimistic"
    CUSTOM = "custom"


class SimulationRequest(BaseModel):
    """Modelo para requisição de simulação."""
    simulation_type: SimulationType
    scenario_type: ScenarioType
    region_code: str
    start_date: date
    end_date: date
    parameters: Dict[str, Any]
    monte_carlo_runs: int = 1000
    confidence_level: float = 0.95
    include_sensitivity_analysis: bool = False


class SimulationResult(BaseModel):
    """Resultado individual de simulação."""
    date: date
    metric_name: str
    mean_value: float
    median_value: float
    std_deviation: float
    percentile_5: float
    percentile_25: float
    percentile_75: float
    percentile_95: float
    min_value: float
    max_value: float


class SimulationResponse(BaseModel):
    """Modelo para resposta de simulação."""
    request_id: str
    simulation_type: SimulationType
    scenario_type: ScenarioType
    region_info: Dict[str, Any]
    results: List[SimulationResult]
    summary_statistics: Dict[str, Any]
    sensitivity_analysis: Optional[Dict[str, Any]] = None
    parameters_used: Dict[str, Any]
    execution_time_seconds: float
    generated_at: datetime
    metadata: Dict[str, Any] = {}