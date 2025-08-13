"""Modelos Pydantic para a API Saúde360 Forecast.

Este módulo contém os modelos de dados utilizados pela API para validação
e serialização de requisições e respostas.
"""

from .forecast import ForecastRequest, ForecastResponse, ForecastBatch
from .simulation import SimulationRequest, SimulationResponse
from .auth import LoginRequest, RefreshTokenRequest, UserCreate, UserUpdate, PasswordChangeRequest

__all__ = [
    "ForecastRequest",
    "ForecastResponse", 
    "ForecastBatch",
    "SimulationRequest",
    "SimulationResponse",
    "LoginRequest",
    "RefreshTokenRequest",
    "UserCreate",
    "UserUpdate",
    "PasswordChangeRequest"
]