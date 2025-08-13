"""Modelos Pydantic para autenticação e gerenciamento de usuários.

Este módulo define os modelos de dados para endpoints de autenticação,
registro de usuários e gerenciamento de tokens JWT.
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from enum import Enum


class UserRole(str, Enum):
    """Roles de usuário do sistema."""
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class LoginRequest(BaseModel):
    """Modelo para requisição de login."""
    email: str
    password: str


class RefreshTokenRequest(BaseModel):
    """Modelo para requisição de refresh token."""
    refresh_token: str


class UserCreate(BaseModel):
    """Modelo para criação de usuário."""
    email: str
    password: str
    full_name: str
    role: UserRole = UserRole.VIEWER
    organization: Optional[str] = None


class UserUpdate(BaseModel):
    """Modelo para atualização de usuário."""
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    organization: Optional[str] = None
    is_active: Optional[bool] = None


class PasswordChangeRequest(BaseModel):
    """Modelo para alteração de senha."""
    current_password: str
    new_password: str


class UserResponse(BaseModel):
    """Modelo para resposta de dados do usuário."""
    id: int
    email: str
    full_name: str
    role: UserRole
    organization: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class TokenResponse(BaseModel):
    """Modelo para resposta de tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse