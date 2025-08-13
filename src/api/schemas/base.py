# =============================================================================
# SAÚDE360 FORECAST - BASE SCHEMAS
# =============================================================================

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional, Generic, TypeVar
from datetime import datetime
from enum import Enum

T = TypeVar('T')

class BaseResponse(BaseModel):
    """Base response model for all API responses."""
    success: bool = Field(True, description="Indica se a operação foi bem-sucedida")
    message: Optional[str] = Field(None, description="Mensagem adicional")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp da resposta")

class ErrorResponse(BaseResponse):
    """Error response model."""
    success: bool = Field(False, description="Indica falha na operação")
    error_code: Optional[str] = Field(None, description="Código do erro")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Detalhes adicionais do erro")

class PaginatedResponse(BaseResponse, Generic[T]):
    """Paginated response model."""
    data: List[T] = Field(..., description="Lista de dados paginados")
    total: int = Field(..., description="Total de registros")
    page: int = Field(..., description="Página atual")
    page_size: int = Field(..., description="Tamanho da página")
    total_pages: int = Field(..., description="Total de páginas")
    has_next: bool = Field(..., description="Indica se há próxima página")
    has_previous: bool = Field(..., description="Indica se há página anterior")

class HealthStatus(str, Enum):
    """Health check status enum."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"

class ModelStatus(str, Enum):
    """ML Model status enum."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    TRAINING = "training"
    ERROR = "error"

class PeriodType(str, Enum):
    """Period type enum for analytics."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

class SortOrder(str, Enum):
    """Sort order enum."""
    ASC = "asc"
    DESC = "desc"

class FilterOperator(str, Enum):
    """Filter operator enum."""
    EQUALS = "eq"
    NOT_EQUALS = "ne"
    GREATER_THAN = "gt"
    GREATER_EQUAL = "ge"
    LESS_THAN = "lt"
    LESS_EQUAL = "le"
    CONTAINS = "contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    IN = "in"
    NOT_IN = "not_in"

class BaseFilter(BaseModel):
    """Base filter model."""
    field: str = Field(..., description="Campo a ser filtrado")
    operator: FilterOperator = Field(..., description="Operador de filtro")
    value: Any = Field(..., description="Valor do filtro")

class BasePaginationRequest(BaseModel):
    """Base pagination request model."""
    page: int = Field(1, ge=1, description="Número da página")
    page_size: int = Field(50, ge=1, le=1000, description="Tamanho da página")
    sort_by: Optional[str] = Field(None, description="Campo para ordenação")
    sort_order: SortOrder = Field(SortOrder.ASC, description="Ordem de classificação")
    filters: Optional[List[BaseFilter]] = Field(None, description="Filtros aplicados")

class BaseSearchRequest(BaseModel):
    """Base search request model."""
    query: str = Field(..., min_length=1, max_length=200, description="Termo de busca")
    limit: int = Field(10, ge=1, le=100, description="Limite de resultados")
    fields: Optional[List[str]] = Field(None, description="Campos específicos para busca")

class ValidationError(BaseModel):
    """Validation error model."""
    field: str = Field(..., description="Campo com erro")
    message: str = Field(..., description="Mensagem de erro")
    code: str = Field(..., description="Código do erro")

class APIMetadata(BaseModel):
    """API metadata model."""
    version: str = Field(..., description="Versão da API")
    environment: str = Field(..., description="Ambiente (dev/staging/prod)")
    build_date: datetime = Field(..., description="Data de build")
    commit_hash: Optional[str] = Field(None, description="Hash do commit")
    features: List[str] = Field(default_factory=list, description="Features habilitadas")