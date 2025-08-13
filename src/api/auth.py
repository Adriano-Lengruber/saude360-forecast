"""Sistema de autenticação para a API Saúde360 Forecast.

Este módulo implementa autenticação JWT, autorização baseada em roles
e middleware de segurança para a API FastAPI.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from functools import wraps

import jwt
import bcrypt
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_database, DatabaseManager

logger = logging.getLogger(__name__)

# Configurações JWT
SECRET_KEY = "sua-chave-secreta-muito-segura-aqui-mude-em-producao"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Security scheme
security = HTTPBearer()


class UserRole:
    """Roles de usuário do sistema."""
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    USER = "USER"
    VIEWER = "VIEWER"


class TokenData(BaseModel):
    """Dados do token JWT."""
    user_id: str
    email: str
    role: str
    municipio_id: Optional[str] = None
    exp: datetime


class LoginRequest(BaseModel):
    """Modelo para requisição de login."""
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Modelo para resposta de login."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Dict[str, Any]


class RefreshTokenRequest(BaseModel):
    """Modelo para requisição de refresh token."""
    refresh_token: str


class UserCreate(BaseModel):
    """Modelo para criação de usuário."""
    email: EmailStr
    password: str
    nome: str
    role: str = UserRole.USER
    municipio_id: Optional[str] = None


class UserResponse(BaseModel):
    """Modelo para resposta de usuário."""
    id: str
    email: str
    nome: str
    role: str
    municipio_id: Optional[str]
    ativo: bool
    created_at: datetime
    ultimo_login: Optional[datetime]


class AuthService:
    """Serviço de autenticação."""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Gera hash da senha.
        
        Args:
            password: Senha em texto plano
            
        Returns:
            Hash da senha
        """
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """Verifica se a senha está correta.
        
        Args:
            password: Senha em texto plano
            hashed_password: Hash da senha
            
        Returns:
            True se senha está correta
        """
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Cria token de acesso JWT.
        
        Args:
            data: Dados para incluir no token
            expires_delta: Tempo de expiração
            
        Returns:
            Token JWT
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        
        return encoded_jwt
    
    @staticmethod
    def create_refresh_token(data: Dict[str, Any]) -> str:
        """Cria token de refresh.
        
        Args:
            data: Dados para incluir no token
            
        Returns:
            Refresh token JWT
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire, "type": "refresh"})
        
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def verify_token(token: str) -> TokenData:
        """Verifica e decodifica token JWT.
        
        Args:
            token: Token JWT
            
        Returns:
            Dados do token
            
        Raises:
            HTTPException: Se token é inválido
        """
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            
            user_id: str = payload.get("sub")
            email: str = payload.get("email")
            role: str = payload.get("role")
            municipio_id: Optional[str] = payload.get("municipio_id")
            exp: datetime = datetime.fromtimestamp(payload.get("exp"))
            
            if user_id is None or email is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token inválido",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            return TokenData(
                user_id=user_id,
                email=email,
                role=role,
                municipio_id=municipio_id,
                exp=exp
            )
        
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expirado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    @staticmethod
    async def authenticate_user(email: str, password: str, db: DatabaseManager) -> Optional[Dict[str, Any]]:
        """Autentica usuário.
        
        Args:
            email: Email do usuário
            password: Senha do usuário
            db: Sessão do banco de dados
            
        Returns:
            Dados do usuário se autenticação bem-sucedida
        """
        try:
            # Buscar usuário no banco
            query = text("""
                SELECT id, email, password_hash, nome, role, municipio_id, ativo
                FROM users 
                WHERE email = :email AND ativo = TRUE
            """)
            
            result = await db.execute(query, {"email": email})
            user_row = result.fetchone()
            
            if not user_row:
                return None
            
            user_data = dict(user_row._mapping)
            
            # Verificar senha
            if not AuthService.verify_password(password, user_data['password_hash']):
                return None
            
            # Atualizar último login
            update_query = text("""
                UPDATE users 
                SET ultimo_login = CURRENT_TIMESTAMP 
                WHERE id = :user_id
            """)
            
            await db.execute(update_query, {"user_id": user_data['id']})
            await db.commit()
            
            # Remover hash da senha dos dados retornados
            del user_data['password_hash']
            
            return user_data
        
        except Exception as e:
            logger.error(f"Erro na autenticação: {e}")
            return None
    
    @staticmethod
    async def create_user(user_data: UserCreate, db: DatabaseManager) -> Dict[str, Any]:
        """Cria novo usuário.
        
        Args:
            user_data: Dados do usuário
            db: Sessão do banco de dados
            
        Returns:
            Dados do usuário criado
            
        Raises:
            HTTPException: Se email já existe
        """
        try:
            # Verificar se email já existe
            check_query = text("SELECT id FROM users WHERE email = :email")
            result = await db.execute(check_query, {"email": user_data.email})
            
            if result.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email já cadastrado"
                )
            
            # Hash da senha
            password_hash = AuthService.hash_password(user_data.password)
            
            # Inserir usuário
            insert_query = text("""
                INSERT INTO users (email, password_hash, nome, role, municipio_id, ativo)
                VALUES (:email, :password_hash, :nome, :role, :municipio_id, TRUE)
                RETURNING id, email, nome, role, municipio_id, ativo, created_at
            """)
            
            result = await db.execute(insert_query, {
                "email": user_data.email,
                "password_hash": password_hash,
                "nome": user_data.nome,
                "role": user_data.role,
                "municipio_id": user_data.municipio_id
            })
            
            await db.commit()
            
            user_row = result.fetchone()
            return dict(user_row._mapping)
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erro ao criar usuário: {e}")
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erro interno do servidor"
            )


# Dependências de autenticação
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: DatabaseManager = Depends(get_database)
) -> Dict[str, Any]:
    """Obtém usuário atual a partir do token.
    
    Args:
        credentials: Credenciais HTTP Bearer
        db: Sessão do banco de dados
        
    Returns:
        Dados do usuário atual
        
    Raises:
        HTTPException: Se token é inválido ou usuário não encontrado
    """
    token_data = AuthService.verify_token(credentials.credentials)
    
    # Buscar usuário no banco
    query = text("""
        SELECT id, email, nome, role, municipio_id, ativo, created_at, ultimo_login
        FROM users 
        WHERE id = :user_id AND ativo = TRUE
    """)
    
    result = await db.execute(query, {"user_id": token_data.user_id})
    user_row = result.fetchone()
    
    if not user_row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return dict(user_row._mapping)


def require_role(required_roles: List[str]):
    """Decorator para exigir roles específicos.
    
    Args:
        required_roles: Lista de roles permitidos
        
    Returns:
        Decorator function
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extrair usuário atual dos kwargs
            current_user = kwargs.get('current_user')
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Usuário não autenticado"
                )
            
            if current_user['role'] not in required_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Permissões insuficientes"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# Dependências de autorização
async def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Exige role de administrador.
    
    Args:
        current_user: Usuário atual
        
    Returns:
        Dados do usuário
        
    Raises:
        HTTPException: Se usuário não é admin
    """
    if current_user['role'] != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores"
        )
    return current_user


async def require_manager_or_admin(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Exige role de manager ou admin.
    
    Args:
        current_user: Usuário atual
        
    Returns:
        Dados do usuário
        
    Raises:
        HTTPException: Se usuário não tem permissão
    """
    if current_user['role'] not in [UserRole.ADMIN, UserRole.MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a gestores e administradores"
        )
    return current_user


# Middleware de auditoria
class AuditMiddleware:
    """Middleware para auditoria de ações."""
    
    @staticmethod
    async def log_action(
        user_id: str,
        action: str,
        table_affected: Optional[str] = None,
        record_id: Optional[str] = None,
        old_data: Optional[Dict] = None,
        new_data: Optional[Dict] = None,
        request: Optional[Request] = None,
        db: Optional[DatabaseManager] = None
    ):
        """Registra ação de auditoria.
        
        Args:
            user_id: ID do usuário
            action: Ação realizada
            table_affected: Tabela afetada
            record_id: ID do registro
            old_data: Dados anteriores
            new_data: Dados novos
            request: Request HTTP
            db: Sessão do banco
        """
        try:
            if not db:
                return
            
            ip_address = None
            user_agent = None
            
            if request:
                ip_address = request.client.host if request.client else None
                user_agent = request.headers.get("user-agent")
            
            insert_query = text("""
                INSERT INTO audit_logs 
                (user_id, acao, tabela_afetada, registro_id, dados_anteriores, 
                 dados_novos, ip_address, user_agent)
                VALUES (:user_id, :acao, :tabela_afetada, :registro_id, 
                        :dados_anteriores, :dados_novos, :ip_address, :user_agent)
            """)
            
            await db.execute(insert_query, {
                "user_id": user_id,
                "acao": action,
                "tabela_afetada": table_affected,
                "registro_id": record_id,
                "dados_anteriores": old_data,
                "dados_novos": new_data,
                "ip_address": ip_address,
                "user_agent": user_agent
            })
            
            await db.commit()
            
        except Exception as e:
            logger.error(f"Erro ao registrar auditoria: {e}")


# Utilitários de segurança
class SecurityUtils:
    """Utilitários de segurança."""
    
    @staticmethod
    def validate_password_strength(password: str) -> List[str]:
        """Valida força da senha.
        
        Args:
            password: Senha a validar
            
        Returns:
            Lista de erros de validação
        """
        errors = []
        
        if len(password) < 8:
            errors.append("Senha deve ter pelo menos 8 caracteres")
        
        if not any(c.isupper() for c in password):
            errors.append("Senha deve ter pelo menos uma letra maiúscula")
        
        if not any(c.islower() for c in password):
            errors.append("Senha deve ter pelo menos uma letra minúscula")
        
        if not any(c.isdigit() for c in password):
            errors.append("Senha deve ter pelo menos um número")
        
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            errors.append("Senha deve ter pelo menos um caractere especial")
        
        return errors
    
    @staticmethod
    def sanitize_input(input_str: str) -> str:
        """Sanitiza entrada do usuário.
        
        Args:
            input_str: String de entrada
            
        Returns:
            String sanitizada
        """
        if not input_str:
            return ""
        
        # Remove caracteres perigosos
        dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', '|', '`']
        sanitized = input_str
        
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')
        
        return sanitized.strip()
    
    @staticmethod
    def is_safe_redirect_url(url: str, allowed_hosts: List[str]) -> bool:
        """Verifica se URL de redirect é segura.
        
        Args:
            url: URL para verificar
            allowed_hosts: Lista de hosts permitidos
            
        Returns:
            True se URL é segura
        """
        if not url:
            return False
        
        # URLs relativas são seguras
        if url.startswith('/'):
            return True
        
        # Verificar se host está na lista permitida
        from urllib.parse import urlparse
        parsed = urlparse(url)
        
        return parsed.netloc in allowed_hosts


# Rate limiting (implementação básica)
class RateLimiter:
    """Rate limiter básico."""
    
    def __init__(self):
        self.requests = {}
    
    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        """Verifica se requisição é permitida.
        
        Args:
            key: Chave única (IP, user_id, etc.)
            limit: Limite de requisições
            window: Janela de tempo em segundos
            
        Returns:
            True se requisição é permitida
        """
        now = datetime.utcnow().timestamp()
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Remover requisições antigas
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if now - req_time < window
        ]
        
        # Verificar limite
        if len(self.requests[key]) >= limit:
            return False
        
        # Adicionar requisição atual
        self.requests[key].append(now)
        return True


# Instância global do rate limiter
rate_limiter = RateLimiter()