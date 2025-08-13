# =============================================================================
# SAÚDE360 FORECAST - ML PIPELINES
# =============================================================================

"""
Pipelines de Machine Learning usando Prefect.

Este módulo contém:
- Pipeline de forecasting de filas
- Pipeline de análise de risco
- Pipeline de treinamento de modelos
- Workflows de processamento de dados
"""

from .forecast_pipeline import forecast_flow
from .training_pipeline import training_flow
from .risk_pipeline import risk_analysis_flow

__all__ = [
    "forecast_flow",
    "training_flow", 
    "risk_analysis_flow"
]