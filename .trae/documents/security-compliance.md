# Segurança e Compliance - Saúde360 Forecast

## 🔒 Visão Geral de Segurança

O Saúde360 Forecast adota uma abordagem de **Security by Design**, implementando controles de segurança em todas as camadas da aplicação, desde o desenvolvimento até a operação em produção.

### Princípios de Segurança

1. **Defesa em Profundidade**: Múltiplas camadas de proteção
2. **Princípio do Menor Privilégio**: Acesso mínimo necessário
3. **Zero Trust**: Verificação contínua de identidade e acesso
4. **Transparência**: Auditoria e monitoramento contínuo
5. **Privacy by Design**: Proteção de dados desde a concepção

## 🛡️ Arquitetura de Segurança

```mermaid
graph TB
    subgraph "External Layer"
        WAF[Web Application Firewall]
        CDN[CDN + DDoS Protection]
        LB[Load Balancer + SSL]
    end
    
    subgraph "Application Layer"
        API[FastAPI + Auth]
        UI[Streamlit + Session]
        WORKER[Prefect Workers]
    end
    
    subgraph "Data Layer"
        DB[(Encrypted Database)]
        CACHE[(Redis + TLS)]
        STORAGE[(S3 + Encryption)]
    end
    
    subgraph "Security Services"
        IAM[Identity & Access Management]
        VAULT[Secrets Management]
        MONITOR[Security Monitoring]
        BACKUP[Encrypted Backups]
    end
    
    CDN --> WAF
    WAF --> LB
    LB --> API
    LB --> UI
    
    API --> IAM
    API --> VAULT
    API --> DB
    API --> CACHE
    
    WORKER --> VAULT
    WORKER --> DB
    WORKER --> STORAGE
    
    MONITOR --> API
    MONITOR --> DB
    MONITOR --> WORKER
    
    BACKUP --> DB
    BACKUP --> STORAGE
```

## 🔐 Controles de Segurança

### 1. Autenticação e Autorização

#### Autenticação de Usuários

```python
# src/api/auth/authentication.py
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
import structlog

logger = structlog.get_logger()
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthenticationService:
    def __init__(self):
        self.secret_key = os.getenv("JWT_SECRET_KEY")
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica senha usando bcrypt."""
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Gera hash da senha."""
        return pwd_context.hash(password)
    
    def create_access_token(self, data: dict) -> str:
        """Cria JWT token."""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        
        logger.info(
            "access_token_created",
            user_id=data.get("sub"),
            expires_at=expire.isoformat()
        )
        
        return encoded_jwt
    
    async def get_current_user(self, credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Valida token JWT e retorna usuário atual."""
        credentials_exception = HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
        try:
            payload = jwt.decode(credentials.credentials, self.secret_key, algorithms=[self.algorithm])
            user_id: str = payload.get("sub")
            if user_id is None:
                raise credentials_exception
        except JWTError:
            logger.warning("invalid_jwt_token", token=credentials.credentials[:20])
            raise credentials_exception
        
        user = await self.get_user_by_id(user_id)
        if user is None:
            raise credentials_exception
        
        return user
```

#### Controle de Acesso Baseado em Roles (RBAC)

```python
# src/api/auth/authorization.py
from enum import Enum
from functools import wraps
from fastapi import HTTPException

class UserRole(Enum):
    CITIZEN = "citizen"
    HEALTH_PROFESSIONAL = "health_professional"
    MANAGER = "manager"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"

class Permission(Enum):
    READ_PUBLIC_DATA = "read_public_data"
    READ_DETAILED_DATA = "read_detailed_data"
    WRITE_DATA = "write_data"
    MANAGE_USERS = "manage_users"
    ADMIN_ACCESS = "admin_access"

# Mapeamento de roles para permissões
ROLE_PERMISSIONS = {
    UserRole.CITIZEN: [Permission.READ_PUBLIC_DATA],
    UserRole.HEALTH_PROFESSIONAL: [
        Permission.READ_PUBLIC_DATA,
        Permission.READ_DETAILED_DATA
    ],
    UserRole.MANAGER: [
        Permission.READ_PUBLIC_DATA,
        Permission.READ_DETAILED_DATA,
        Permission.WRITE_DATA
    ],
    UserRole.ADMIN: [
        Permission.READ_PUBLIC_DATA,
        Permission.READ_DETAILED_DATA,
        Permission.WRITE_DATA,
        Permission.MANAGE_USERS
    ],
    UserRole.SUPER_ADMIN: list(Permission)  # Todas as permissões
}

def require_permission(permission: Permission):
    """Decorator para verificar permissões."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
            if permission not in user_permissions:
                logger.warning(
                    "access_denied",
                    user_id=current_user.id,
                    required_permission=permission.value,
                    user_role=current_user.role.value
                )
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

### 2. Criptografia e Proteção de Dados

#### Criptografia em Trânsito

```nginx
# nginx/ssl.conf
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
ssl_prefer_server_ciphers off;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 10m;
ssl_stapling on;
ssl_stapling_verify on;

# HSTS
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

# Security headers
add_header X-Frame-Options DENY;
add_header X-Content-Type-Options nosniff;
add_header X-XSS-Protection "1; mode=block";
add_header Referrer-Policy "strict-origin-when-cross-origin";
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';";
```

#### Criptografia em Repouso

```python
# src/shared/encryption.py
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os

class EncryptionService:
    def __init__(self):
        self.key = self._get_or_create_key()
        self.fernet = Fernet(self.key)
    
    def _get_or_create_key(self) -> bytes:
        """Obtém ou cria chave de criptografia."""
        key_env = os.getenv("ENCRYPTION_KEY")
        if key_env:
            return key_env.encode()
        
        # Gera nova chave se não existir
        password = os.getenv("ENCRYPTION_PASSWORD", "default_password").encode()
        salt = os.getenv("ENCRYPTION_SALT", "default_salt").encode()
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key
    
    def encrypt(self, data: str) -> str:
        """Criptografa dados sensíveis."""
        encrypted_data = self.fernet.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Descriptografa dados."""
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_data = self.fernet.decrypt(encrypted_bytes)
        return decrypted_data.decode()

# Uso para dados sensíveis
encryption_service = EncryptionService()

# Criptografar dados antes de salvar no banco
sensitive_data = "informação_confidencial"
encrypted_data = encryption_service.encrypt(sensitive_data)

# Descriptografar ao recuperar
decrypted_data = encryption_service.decrypt(encrypted_data)
```

### 3. Validação e Sanitização de Entrada

```python
# src/api/validation/input_validation.py
from pydantic import BaseModel, validator, Field
from typing import Optional, List
import re
from html import escape

class WaitlistForecastRequest(BaseModel):
    uf: str = Field(..., min_length=2, max_length=2)
    municipio: Optional[str] = Field(None, min_length=1, max_length=100)
    especialidade: Optional[str] = Field(None, min_length=1, max_length=100)
    horizon: int = Field(12, ge=1, le=52)
    
    @validator('uf')
    def validate_uf(cls, v):
        """Valida código do estado."""
        valid_ufs = [
            'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO',
            'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI',
            'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'
        ]
        if v.upper() not in valid_ufs:
            raise ValueError('Invalid state code')
        return v.upper()
    
    @validator('municipio', 'especialidade')
    def sanitize_text_fields(cls, v):
        """Sanitiza campos de texto."""
        if v is None:
            return v
        
        # Remove caracteres perigosos
        v = re.sub(r'[<>"\'\/]', '', v)
        # Escape HTML
        v = escape(v)
        # Remove espaços extras
        v = ' '.join(v.split())
        
        return v

class InputSanitizer:
    @staticmethod
    def sanitize_sql_input(value: str) -> str:
        """Sanitiza entrada para prevenir SQL injection."""
        if not isinstance(value, str):
            return value
        
        # Remove caracteres perigosos para SQL
        dangerous_chars = ["'", '"', ';', '--', '/*', '*/', 'xp_', 'sp_']
        for char in dangerous_chars:
            value = value.replace(char, '')
        
        return value.strip()
    
    @staticmethod
    def validate_file_upload(filename: str, content: bytes) -> bool:
        """Valida uploads de arquivo."""
        # Extensões permitidas
        allowed_extensions = ['.csv', '.xlsx', '.json']
        if not any(filename.lower().endswith(ext) for ext in allowed_extensions):
            return False
        
        # Tamanho máximo (10MB)
        if len(content) > 10 * 1024 * 1024:
            return False
        
        # Verificação de magic bytes
        magic_bytes = {
            b'\x50\x4b\x03\x04': '.xlsx',  # ZIP/XLSX
            b'\x7b': '.json',              # JSON
        }
        
        for magic, ext in magic_bytes.items():
            if content.startswith(magic) and filename.lower().endswith(ext):
                return True
        
        # CSV (texto simples)
        if filename.lower().endswith('.csv'):
            try:
                content.decode('utf-8')
                return True
            except UnicodeDecodeError:
                return False
        
        return False
```

### 4. Rate Limiting e Proteção DDoS

```python
# src/api/middleware/rate_limiting.py
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import redis
import time
import structlog

logger = structlog.get_logger()

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, redis_client: redis.Redis):
        super().__init__(app)
        self.redis = redis_client
        
        # Configurações de rate limiting
        self.rate_limits = {
            '/api/v1/waitlist/forecast': {'requests': 60, 'window': 60},  # 60 req/min
            '/api/v1/shortage/risk': {'requests': 30, 'window': 60},      # 30 req/min
            '/api/v1/what-if/simulate': {'requests': 10, 'window': 60},   # 10 req/min
            'default': {'requests': 100, 'window': 60}                    # 100 req/min
        }
    
    async def dispatch(self, request: Request, call_next):
        client_ip = self._get_client_ip(request)
        endpoint = request.url.path
        
        # Verifica rate limit
        if await self._is_rate_limited(client_ip, endpoint):
            logger.warning(
                "rate_limit_exceeded",
                client_ip=client_ip,
                endpoint=endpoint,
                user_agent=request.headers.get("user-agent")
            )
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": "60"}
            )
        
        response = await call_next(request)
        
        # Adiciona headers de rate limit
        limit_info = self._get_rate_limit_info(endpoint)
        remaining = await self._get_remaining_requests(client_ip, endpoint)
        
        response.headers["X-RateLimit-Limit"] = str(limit_info['requests'])
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + limit_info['window'])
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Obtém IP real do cliente considerando proxies."""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host
    
    def _get_rate_limit_info(self, endpoint: str) -> dict:
        """Obtém configuração de rate limit para endpoint."""
        for pattern, config in self.rate_limits.items():
            if pattern in endpoint or pattern == 'default':
                return config
        return self.rate_limits['default']
    
    async def _is_rate_limited(self, client_ip: str, endpoint: str) -> bool:
        """Verifica se cliente excedeu rate limit."""
        limit_info = self._get_rate_limit_info(endpoint)
        key = f"rate_limit:{client_ip}:{endpoint}"
        
        current_requests = await self.redis.get(key)
        if current_requests is None:
            await self.redis.setex(key, limit_info['window'], 1)
            return False
        
        if int(current_requests) >= limit_info['requests']:
            return True
        
        await self.redis.incr(key)
        return False
    
    async def _get_remaining_requests(self, client_ip: str, endpoint: str) -> int:
        """Obtém número de requests restantes."""
        limit_info = self._get_rate_limit_info(endpoint)
        key = f"rate_limit:{client_ip}:{endpoint}"
        
        current_requests = await self.redis.get(key)
        if current_requests is None:
            return limit_info['requests']
        
        return max(0, limit_info['requests'] - int(current_requests))
```

### 5. Logging e Monitoramento de Segurança

```python
# src/shared/security_logging.py
import structlog
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

class SecurityEventType(Enum):
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    DATA_ACCESS = "data_access"
    ADMIN_ACTION = "admin_action"
    SECURITY_SCAN = "security_scan"

class SecurityLogger:
    def __init__(self):
        self.logger = structlog.get_logger("security")
    
    def log_security_event(
        self,
        event_type: SecurityEventType,
        user_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        endpoint: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """Registra evento de segurança."""
        event_data = {
            "event_type": event_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "client_ip": client_ip,
            "user_agent": user_agent,
            "endpoint": endpoint,
            "severity": self._get_severity(event_type),
            "details": details or {}
        }
        
        # Remove campos None
        event_data = {k: v for k, v in event_data.items() if v is not None}
        
        self.logger.info("security_event", **event_data)
        
        # Alertas para eventos críticos
        if self._is_critical_event(event_type):
            self._send_security_alert(event_data)
    
    def _get_severity(self, event_type: SecurityEventType) -> str:
        """Determina severidade do evento."""
        critical_events = [
            SecurityEventType.UNAUTHORIZED_ACCESS,
            SecurityEventType.SUSPICIOUS_ACTIVITY,
            SecurityEventType.ADMIN_ACTION
        ]
        
        warning_events = [
            SecurityEventType.LOGIN_FAILURE,
            SecurityEventType.RATE_LIMIT_EXCEEDED
        ]
        
        if event_type in critical_events:
            return "critical"
        elif event_type in warning_events:
            return "warning"
        else:
            return "info"
    
    def _is_critical_event(self, event_type: SecurityEventType) -> bool:
        """Verifica se evento é crítico."""
        return self._get_severity(event_type) == "critical"
    
    def _send_security_alert(self, event_data: Dict[str, Any]):
        """Envia alerta de segurança."""
        # Implementar integração com sistema de alertas
        # (Slack, email, PagerDuty, etc.)
        pass

# Instância global
security_logger = SecurityLogger()
```

## 📋 Compliance e Regulamentações

### LGPD (Lei Geral de Proteção de Dados)

#### Mapeamento de Dados Pessoais

```python
# src/shared/data_classification.py
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional

class DataClassification(Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"

class PersonalDataType(Enum):
    IDENTIFYING = "identifying"        # CPF, RG, etc.
    SENSITIVE = "sensitive"            # Dados de saúde
    BEHAVIORAL = "behavioral"          # Padrões de uso
    DEMOGRAPHIC = "demographic"        # Idade, gênero

@dataclass
class DataField:
    name: str
    classification: DataClassification
    personal_data_type: Optional[PersonalDataType]
    retention_period_days: int
    encryption_required: bool
    anonymization_method: Optional[str]
    legal_basis: str

# Mapeamento de campos de dados
DATA_CATALOG = {
    "user_email": DataField(
        name="user_email",
        classification=DataClassification.CONFIDENTIAL,
        personal_data_type=PersonalDataType.IDENTIFYING,
        retention_period_days=2555,  # 7 anos
        encryption_required=True,
        anonymization_method="hash",
        legal_basis="Consentimento do titular"
    ),
    "health_data": DataField(
        name="health_data",
        classification=DataClassification.RESTRICTED,
        personal_data_type=PersonalDataType.SENSITIVE,
        retention_period_days=1825,  # 5 anos
        encryption_required=True,
        anonymization_method="k_anonymity",
        legal_basis="Interesse público"
    ),
    "usage_analytics": DataField(
        name="usage_analytics",
        classification=DataClassification.INTERNAL,
        personal_data_type=PersonalDataType.BEHAVIORAL,
        retention_period_days=365,   # 1 ano
        encryption_required=False,
        anonymization_method="aggregation",
        legal_basis="Interesse legítimo"
    )
}
```

#### Implementação de Direitos do Titular

```python
# src/api/lgpd/data_subject_rights.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import structlog

logger = structlog.get_logger()
router = APIRouter(prefix="/api/v1/privacy", tags=["privacy"])

class DataSubjectRequest(BaseModel):
    email: EmailStr
    request_type: str  # access, rectification, erasure, portability
    description: Optional[str]
    verification_code: Optional[str]

class DataExportResponse(BaseModel):
    user_data: dict
    export_date: str
    format: str

@router.post("/request-data-access")
async def request_data_access(request: DataSubjectRequest):
    """Solicita acesso aos dados pessoais (Art. 15 LGPD)."""
    logger.info(
        "data_access_request",
        email=request.email,
        request_type=request.request_type
    )
    
    # Verificar identidade do solicitante
    verification_code = await send_verification_email(request.email)
    
    # Criar ticket de solicitação
    ticket_id = await create_privacy_request_ticket(
        email=request.email,
        request_type="access",
        verification_code=verification_code
    )
    
    return {
        "message": "Solicitação registrada. Verifique seu email.",
        "ticket_id": ticket_id,
        "estimated_response_time": "72 horas"
    }

@router.post("/verify-and-export")
async def verify_and_export_data(request: DataSubjectRequest):
    """Verifica identidade e exporta dados."""
    # Verificar código
    if not await verify_identity_code(request.email, request.verification_code):
        raise HTTPException(status_code=400, detail="Código de verificação inválido")
    
    # Coletar todos os dados do usuário
    user_data = await collect_user_data(request.email)
    
    # Anonimizar dados sensíveis se necessário
    anonymized_data = await anonymize_sensitive_data(user_data)
    
    logger.info(
        "data_exported",
        email=request.email,
        data_fields=list(anonymized_data.keys())
    )
    
    return DataExportResponse(
        user_data=anonymized_data,
        export_date=datetime.utcnow().isoformat(),
        format="json"
    )

@router.delete("/delete-account")
async def delete_user_account(request: DataSubjectRequest):
    """Direito ao esquecimento (Art. 18 LGPD)."""
    # Verificar identidade
    if not await verify_identity_code(request.email, request.verification_code):
        raise HTTPException(status_code=400, detail="Código de verificação inválido")
    
    # Verificar se há obrigações legais de retenção
    retention_check = await check_legal_retention_requirements(request.email)
    if retention_check.has_legal_obligations:
        return {
            "message": "Alguns dados não podem ser excluídos devido a obrigações legais",
            "retained_data": retention_check.retained_categories,
            "retention_period": retention_check.retention_period
        }
    
    # Executar exclusão
    deletion_result = await execute_data_deletion(request.email)
    
    logger.info(
        "account_deleted",
        email=request.email,
        deleted_records=deletion_result.deleted_count
    )
    
    return {
        "message": "Conta e dados excluídos com sucesso",
        "deletion_date": datetime.utcnow().isoformat()
    }
```

### Auditoria e Compliance

```python
# src/shared/audit_trail.py
from sqlalchemy import Column, String, DateTime, Text, Integer
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String(50))
    action = Column(String(100))
    resource = Column(String(100))
    resource_id = Column(String(50))
    old_values = Column(Text)  # JSON
    new_values = Column(Text)  # JSON
    client_ip = Column(String(45))
    user_agent = Column(Text)
    session_id = Column(String(100))
    
class AuditService:
    def __init__(self, db_session):
        self.db = db_session
    
    async def log_action(
        self,
        user_id: str,
        action: str,
        resource: str,
        resource_id: str = None,
        old_values: dict = None,
        new_values: dict = None,
        client_ip: str = None,
        user_agent: str = None,
        session_id: str = None
    ):
        """Registra ação para auditoria."""
        audit_entry = AuditLog(
            user_id=user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            old_values=json.dumps(old_values) if old_values else None,
            new_values=json.dumps(new_values) if new_values else None,
            client_ip=client_ip,
            user_agent=user_agent,
            session_id=session_id
        )
        
        self.db.add(audit_entry)
        await self.db.commit()
    
    async def get_audit_trail(
        self,
        user_id: str = None,
        resource: str = None,
        start_date: datetime = None,
        end_date: datetime = None,
        limit: int = 100
    ) -> List[AuditLog]:
        """Recupera trilha de auditoria."""
        query = self.db.query(AuditLog)
        
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if resource:
            query = query.filter(AuditLog.resource == resource)
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        
        return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
```

## 🔍 Testes de Segurança

### Testes Automatizados de Segurança

```python
# tests/security/test_authentication.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.api.auth.authentication import AuthenticationService

client = TestClient(app)
auth_service = AuthenticationService()

class TestAuthentication:
    def test_login_with_valid_credentials(self):
        """Testa login com credenciais válidas."""
        response = client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "valid_password"
        })
        
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert "token_type" in response.json()
    
    def test_login_with_invalid_credentials(self):
        """Testa login com credenciais inválidas."""
        response = client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "wrong_password"
        })
        
        assert response.status_code == 401
        assert "Invalid credentials" in response.json()["detail"]
    
    def test_access_protected_endpoint_without_token(self):
        """Testa acesso a endpoint protegido sem token."""
        response = client.get("/api/v1/admin/users")
        
        assert response.status_code == 401
    
    def test_access_protected_endpoint_with_invalid_token(self):
        """Testa acesso com token inválido."""
        headers = {"Authorization": "Bearer invalid_token"}
        response = client.get("/api/v1/admin/users", headers=headers)
        
        assert response.status_code == 401
    
    def test_password_hashing(self):
        """Testa se senhas são hasheadas corretamente."""
        password = "test_password"
        hashed = auth_service.get_password_hash(password)
        
        assert hashed != password
        assert auth_service.verify_password(password, hashed)
        assert not auth_service.verify_password("wrong_password", hashed)
    
    def test_jwt_token_expiration(self):
        """Testa expiração de tokens JWT."""
        # Criar token com expiração curta
        token_data = {"sub": "test_user", "exp": datetime.utcnow() - timedelta(minutes=1)}
        expired_token = jwt.encode(token_data, auth_service.secret_key, algorithm="HS256")
        
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = client.get("/api/v1/protected", headers=headers)
        
        assert response.status_code == 401

class TestInputValidation:
    def test_sql_injection_prevention(self):
        """Testa prevenção de SQL injection."""
        malicious_input = "'; DROP TABLE users; --"
        
        response = client.get(f"/api/v1/waitlist/forecast?municipio={malicious_input}")
        
        # Deve retornar erro de validação, não erro de SQL
        assert response.status_code == 422
    
    def test_xss_prevention(self):
        """Testa prevenção de XSS."""
        xss_payload = "<script>alert('xss')</script>"
        
        response = client.post("/api/v1/feedback", json={
            "message": xss_payload
        })
        
        # Verificar se payload foi sanitizado
        if response.status_code == 200:
            assert "<script>" not in response.json().get("message", "")
    
    def test_file_upload_validation(self):
        """Testa validação de upload de arquivos."""
        # Arquivo malicioso
        malicious_file = b"\x4d\x5a\x90\x00"  # PE header
        
        files = {"file": ("malicious.exe", malicious_file, "application/octet-stream")}
        response = client.post("/api/v1/upload", files=files)
        
        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]

class TestRateLimiting:
    def test_rate_limit_enforcement(self):
        """Testa aplicação de rate limiting."""
        # Fazer muitas requisições rapidamente
        responses = []
        for i in range(150):  # Acima do limite de 100/min
            response = client.get("/api/v1/health")
            responses.append(response)
        
        # Algumas requisições devem ser bloqueadas
        blocked_responses = [r for r in responses if r.status_code == 429]
        assert len(blocked_responses) > 0
    
    def test_rate_limit_headers(self):
        """Testa headers de rate limiting."""
        response = client.get("/api/v1/health")
        
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers
```

### Testes de Penetração Automatizados

```python
# tests/security/test_penetration.py
import requests
import pytest
from urllib.parse import urljoin

class TestPenetrationTesting:
    base_url = "http://localhost:8000"
    
    def test_directory_traversal(self):
        """Testa vulnerabilidades de directory traversal."""
        payloads = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32\\drivers\\etc\\hosts",
            "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd"
        ]
        
        for payload in payloads:
            response = requests.get(f"{self.base_url}/api/v1/files/{payload}")
            
            # Não deve retornar conteúdo de arquivos do sistema
            assert response.status_code != 200 or "root:" not in response.text
    
    def test_command_injection(self):
        """Testa vulnerabilidades de command injection."""
        payloads = [
            "; ls -la",
            "| whoami",
            "&& cat /etc/passwd",
            "`id`"
        ]
        
        for payload in payloads:
            response = requests.post(f"{self.base_url}/api/v1/search", json={
                "query": payload
            })
            
            # Não deve executar comandos do sistema
            assert "uid=" not in response.text
            assert "root" not in response.text
    
    def test_header_injection(self):
        """Testa injeção de headers HTTP."""
        malicious_headers = {
            "X-Forwarded-For": "127.0.0.1\r\nX-Injected-Header: malicious",
            "User-Agent": "Mozilla/5.0\r\nX-Injected: true"
        }
        
        response = requests.get(f"{self.base_url}/api/v1/health", headers=malicious_headers)
        
        # Verificar se headers maliciosos não foram processados
        assert "X-Injected-Header" not in response.headers
        assert "X-Injected" not in response.headers
    
    def test_information_disclosure(self):
        """Testa vazamento de informações sensíveis."""
        # Tentar acessar endpoints que podem vazar informações
        sensitive_endpoints = [
            "/api/v1/debug",
            "/api/v1/config",
            "/api/v1/env",
            "/.env",
            "/config.json",
            "/api/v1/admin/logs"
        ]
        
        for endpoint in sensitive_endpoints:
            response = requests.get(f"{self.base_url}{endpoint}")
            
            # Não deve retornar informações sensíveis
            sensitive_patterns = [
                "password", "secret", "key", "token",
                "DATABASE_URL", "SECRET_KEY", "API_KEY"
            ]
            
            for pattern in sensitive_patterns:
                assert pattern.lower() not in response.text.lower()
```

## 📊 Monitoramento de Segurança

### Dashboard de Segurança

```yaml
# monitoring/security-dashboard.yml
apiVersion: v1
kind: ConfigMap
metadata:
  name: security-dashboard
data:
  dashboard.json: |
    {
      "dashboard": {
        "title": "Security Monitoring - Saúde360 Forecast",
        "panels": [
          {
            "title": "Failed Login Attempts",
            "type": "graph",
            "targets": [
              {
                "expr": "rate(security_events_total{event_type=\"login_failure\"}[5m])",
                "legendFormat": "Failed Logins/sec"
              }
            ]
          },
          {
            "title": "Rate Limit Violations",
            "type": "singlestat",
            "targets": [
              {
                "expr": "sum(rate(security_events_total{event_type=\"rate_limit_exceeded\"}[1h]))",
                "legendFormat": "Rate Limit Violations/hour"
              }
            ]
          },
          {
            "title": "Suspicious Activity",
            "type": "table",
            "targets": [
              {
                "expr": "security_events_total{event_type=\"suspicious_activity\"}",
                "format": "table"
              }
            ]
          },
          {
            "title": "Top Attack Sources",
            "type": "piechart",
            "targets": [
              {
                "expr": "topk(10, sum by (client_ip) (security_events_total{severity=\"critical\"}))"
              }
            ]
          }
        ]
      }
    }
```

### Alertas de Segurança

```yaml
# monitoring/security-alerts.yml
groups:
- name: security_alerts
  rules:
  - alert: HighFailedLoginRate
    expr: rate(security_events_total{event_type="login_failure"}[5m]) > 0.1
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "High rate of failed login attempts"
      description: "Failed login rate is {{ $value }} attempts/sec"
  
  - alert: SuspiciousActivity
    expr: security_events_total{event_type="suspicious_activity"} > 0
    for: 0m
    labels:
      severity: critical
    annotations:
      summary: "Suspicious activity detected"
      description: "Suspicious activity from IP {{ $labels.client_ip }}"
  
  - alert: UnauthorizedAdminAccess
    expr: security_events_total{event_type="unauthorized_access", resource="admin"} > 0
    for: 0m
    labels:
      severity: critical
    annotations:
      summary: "Unauthorized admin access attempt"
      description: "Unauthorized access to admin resources from {{ $labels.client_ip }}"
  
  - alert: RateLimitExceeded
    expr: rate(security_events_total{event_type="rate_limit_exceeded"}[5m]) > 1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High rate of rate limit violations"
      description: "Rate limit exceeded {{ $value }} times/sec"
```

## 🔧 Ferramentas de Segurança

### Análise Estática de Código

```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install security tools
      run: |
        pip install bandit safety semgrep
    
    - name: Run Bandit (Python security linter)
      run: |
        bandit -r src/ -f json -o bandit-report.json
        bandit -r src/ -f txt
    
    - name: Run Safety (dependency vulnerability check)
      run: |
        safety check --json --output safety-report.json
        safety check
    
    - name: Run Semgrep (static analysis)
      run: |
        semgrep --config=auto src/
    
    - name: Upload security reports
      uses: actions/upload-artifact@v3
      if: always()
      with:
        name: security-reports
        path: |
          bandit-report.json
          safety-report.json
    
    - name: Comment PR with security findings
      if: github.event_name == 'pull_request'
      uses: actions/github-script@v6
      with:
        script: |
          const fs = require('fs');
          
          // Read Bandit report
          let comment = '## 🔒 Security Scan Results\n\n';
          
          try {
            const banditReport = JSON.parse(fs.readFileSync('bandit-report.json', 'utf8'));
            const highSeverity = banditReport.results.filter(r => r.issue_severity === 'HIGH');
            const mediumSeverity = banditReport.results.filter(r => r.issue_severity === 'MEDIUM');
            
            comment += `**Bandit Results:**\n`;
            comment += `- High severity issues: ${highSeverity.length}\n`;
            comment += `- Medium severity issues: ${mediumSeverity.length}\n\n`;
            
            if (highSeverity.length > 0) {
              comment += '**High Severity Issues:**\n';
              highSeverity.forEach(issue => {
                comment += `- ${issue.test_name}: ${issue.filename}:${issue.line_number}\n`;
              });
            }
          } catch (e) {
            comment += 'Could not parse Bandit report\n';
          }
          
          github.rest.issues.createComment({
            issue_number: context.issue.number,
            owner: context.repo.owner,
            repo: context.repo.repo,
            body: comment
          });
```

### Configuração do WAF

```json
{
  "rules": [
    {
      "name": "SQLInjectionRule",
      "priority": 1,
      "statement": {
        "sqliMatchStatement": {
          "fieldToMatch": {
            "allQueryArguments": {}
          },
          "textTransformations": [
            {
              "priority": 1,
              "type": "URL_DECODE"
            },
            {
              "priority": 2,
              "type": "HTML_ENTITY_DECODE"
            }
          ]
        }
      },
      "action": {
        "block": {}
      }
    },
    {
      "name": "XSSRule",
      "priority": 2,
      "statement": {
        "xssMatchStatement": {
          "fieldToMatch": {
            "body": {}
          },
          "textTransformations": [
            {
              "priority": 1,
              "type": "URL_DECODE"
            },
            {
              "priority": 2,
              "type": "HTML_ENTITY_DECODE"
            }
          ]
        }
      },
      "action": {
        "block": {}
      }
    },
    {
      "name": "RateLimitRule",
      "priority": 3,
      "statement": {
        "rateBasedStatement": {
          "limit": 2000,
          "aggregateKeyType": "IP"
        }
      },
      "action": {
        "block": {}
      }
    }
  ]
}
```

## 📚 Políticas de Segurança

### Política de Senhas

```python
# src/api/auth/password_policy.py
import re
from typing import List, Tuple

class PasswordPolicy:
    MIN_LENGTH = 12
    MAX_LENGTH = 128
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGITS = True
    REQUIRE_SPECIAL_CHARS = True
    SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    
    # Senhas comuns proibidas
    FORBIDDEN_PASSWORDS = [
        "password", "123456", "qwerty", "admin", "letmein",
        "welcome", "monkey", "dragon", "password123", "123456789"
    ]
    
    @classmethod
    def validate_password(cls, password: str) -> Tuple[bool, List[str]]:
        """Valida senha contra política de segurança."""
        errors = []
        
        # Comprimento
        if len(password) < cls.MIN_LENGTH:
            errors.append(f"Senha deve ter pelo menos {cls.MIN_LENGTH} caracteres")
        
        if len(password) > cls.MAX_LENGTH:
            errors.append(f"Senha deve ter no máximo {cls.MAX_LENGTH} caracteres")
        
        # Complexidade
        if cls.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
            errors.append("Senha deve conter pelo menos uma letra maiúscula")
        
        if cls.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
            errors.append("Senha deve conter pelo menos uma letra minúscula")
        
        if cls.REQUIRE_DIGITS and not re.search(r'\d', password):
            errors.append("Senha deve conter pelo menos um dígito")
        
        if cls.REQUIRE_SPECIAL_CHARS and not re.search(f'[{re.escape(cls.SPECIAL_CHARS)}]', password):
            errors.append("Senha deve conter pelo menos um caractere especial")
        
        # Senhas proibidas
        if password.lower() in [p.lower() for p in cls.FORBIDDEN_PASSWORDS]:
            errors.append("Senha muito comum, escolha uma senha mais segura")
        
        # Padrões sequenciais
        if cls._has_sequential_pattern(password):
            errors.append("Senha não deve conter sequências óbvias")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _has_sequential_pattern(password: str) -> bool:
        """Verifica padrões sequenciais na senha."""
        # Sequências numéricas
        for i in range(len(password) - 2):
            if password[i:i+3].isdigit():
                nums = [int(c) for c in password[i:i+3]]
                if nums[1] == nums[0] + 1 and nums[2] == nums[1] + 1:
                    return True
        
        # Sequências alfabéticas
        for i in range(len(password) - 2):
            if password[i:i+3].isalpha():
                chars = password[i:i+3].lower()
                if ord(chars[1]) == ord(chars[0]) + 1 and ord(chars[2]) == ord(chars[1]) + 1:
                    return True
        
        return False
```

### Política de Retenção de Dados

```python
# src/shared/data_retention.py
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List
import structlog

logger = structlog.get_logger()

class RetentionPeriod(Enum):
    DAYS_30 = 30
    DAYS_90 = 90
    DAYS_365 = 365
    DAYS_1825 = 1825  # 5 anos
    DAYS_2555 = 2555  # 7 anos
    PERMANENT = -1

class DataRetentionPolicy:
    # Política de retenção por tipo de dado
    RETENTION_POLICIES = {
        "user_sessions": RetentionPeriod.DAYS_30,
        "api_logs": RetentionPeriod.DAYS_90,
        "audit_logs": RetentionPeriod.DAYS_2555,
        "user_data": RetentionPeriod.DAYS_2555,
        "health_predictions": RetentionPeriod.DAYS_1825,
        "system_metrics": RetentionPeriod.DAYS_365,
        "security_events": RetentionPeriod.DAYS_2555,
        "backup_data": RetentionPeriod.DAYS_365
    }
    
    @classmethod
    async def cleanup_expired_data(cls):
        """Remove dados expirados conforme política de retenção."""
        logger.info("starting_data_cleanup")
        
        for data_type, retention_period in cls.RETENTION_POLICIES.items():
            if retention_period == RetentionPeriod.PERMANENT:
                continue
            
            cutoff_date = datetime.utcnow() - timedelta(days=retention_period.value)
            
            try:
                deleted_count = await cls._delete_expired_data(data_type, cutoff_date)
                logger.info(
                    "data_cleanup_completed",
                    data_type=data_type,
                    deleted_count=deleted_count,
                    cutoff_date=cutoff_date.isoformat()
                )
            except Exception as e:
                logger.error(
                    "data_cleanup_failed",
                    data_type=data_type,
                    error=str(e)
                )
    
    @staticmethod
    async def _delete_expired_data(data_type: str, cutoff_date: datetime) -> int:
        """Remove dados específicos expirados."""
        # Implementação específica para cada tipo de dado
        deletion_queries = {
            "user_sessions": "DELETE FROM user_sessions WHERE created_at < %s",
            "api_logs": "DELETE FROM api_logs WHERE timestamp < %s",
            "audit_logs": "DELETE FROM audit_logs WHERE timestamp < %s",
            "system_metrics": "DELETE FROM system_metrics WHERE timestamp < %s"
        }
        
        query = deletion_queries.get(data_type)
        if not query:
            logger.warning("no_deletion_query", data_type=data_type)
            return 0
        
        # Executar query de deleção
        # (implementação específica do banco de dados)
        return 0  # Placeholder
```

---

## 📞 Contato e Suporte de Segurança

### Reportar Vulnerabilidades

**Email**: security@saude360forecast.com  
**PGP Key**: [Chave PGP pública]  
**Bug Bounty**: Programa de recompensas por vulnerabilidades

### Processo de Divulgação Responsável

1. **Reporte**: Envie detalhes da vulnerabilidade
2. **Confirmação**: Confirmamos recebimento em 24h
3. **Investigação**: Análise e reprodução (1-7 dias)
4. **Correção**: Desenvolvimento e teste da correção
5. **Deploy**: Aplicação da correção em produção
6. **Divulgação**: Divulgação coordenada após correção

### Reconhecimento

Pesquisadores de segurança que reportarem vulnerabilidades serão reconhecidos em nosso Hall of Fame, salvo solicitação de anonimato.

---

*Este documento de segurança é atualizado regularmente para refletir as melhores práticas e ameaças emergentes. Última atualização: Janeiro 2024.*