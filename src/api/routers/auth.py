"""Endpoints de autenticação para a API Saúde360 Forecast.

Este módulo define os endpoints para login, logout, registro de usuários,
refresh de tokens e gerenciamento de usuários.
"""

import logging
from datetime import timedelta
from typing import Dict, Any, List

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPAuthorizationCredentials
from ..database import DatabaseManager
from sqlalchemy import text

from ..auth import (
    AuthService, LoginRequest, LoginResponse, RefreshTokenRequest,
    UserCreate, UserResponse, get_current_user, require_admin,
    require_manager_or_admin, AuditMiddleware, SecurityUtils,
    rate_limiter, ACCESS_TOKEN_EXPIRE_MINUTES
)
from ..database import get_database

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    login_data: LoginRequest,
    db: DatabaseManager = Depends(get_database)
):
    """Endpoint de login.
    
    Args:
        request: Request HTTP
        login_data: Dados de login
        db: Sessão do banco de dados
        
    Returns:
        Tokens de acesso e refresh
        
    Raises:
        HTTPException: Se credenciais são inválidas
    """
    try:
        # Rate limiting por IP
        client_ip = request.client.host if request.client else "unknown"
        if not rate_limiter.is_allowed(f"login_{client_ip}", limit=5, window=300):  # 5 tentativas por 5 min
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Muitas tentativas de login. Tente novamente em 5 minutos."
            )
        
        logger.info(f"Tentativa de login para: {login_data.email}")
        
        # Autenticar usuário
        user = await AuthService.authenticate_user(
            email=login_data.email,
            password=login_data.password,
            db=db
        )
        
        if not user:
            # Log de auditoria para tentativa de login falhada
            await AuditMiddleware.log_action(
                user_id="anonymous",
                action="LOGIN_FAILED",
                new_data={"email": login_data.email},
                request=request,
                db=db
            )
            
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou senha incorretos",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Criar tokens
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        token_data = {
            "sub": str(user['id']),
            "email": user['email'],
            "role": user['role'],
            "municipio_id": user['municipio_id']
        }
        
        access_token = AuthService.create_access_token(
            data=token_data,
            expires_delta=access_token_expires
        )
        
        refresh_token = AuthService.create_refresh_token(data=token_data)
        
        # Log de auditoria para login bem-sucedido
        await AuditMiddleware.log_action(
            user_id=str(user['id']),
            action="LOGIN_SUCCESS",
            new_data={"email": user['email']},
            request=request,
            db=db
        )
        
        logger.info(f"Login bem-sucedido para: {user['email']}")
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user={
                "id": str(user['id']),
                "email": user['email'],
                "nome": user['nome'],
                "role": user['role'],
                "municipio_id": user['municipio_id']
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro no login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.post("/refresh", response_model=Dict[str, Any])
async def refresh_token(
    request: Request,
    refresh_data: RefreshTokenRequest,
    db: DatabaseManager = Depends(get_database)
):
    """Endpoint para refresh de token.
    
    Args:
        request: Request HTTP
        refresh_data: Dados do refresh token
        db: Sessão do banco de dados
        
    Returns:
        Novo access token
        
    Raises:
        HTTPException: Se refresh token é inválido
    """
    try:
        # Verificar refresh token
        token_data = AuthService.verify_token(refresh_data.refresh_token)
        
        # Verificar se usuário ainda existe e está ativo
        query = text("""
            SELECT id, email, nome, role, municipio_id, ativo
            FROM users 
            WHERE id = :user_id AND ativo = TRUE
        """)
        
        result = await db.execute(query, {"user_id": token_data.user_id})
        user_row = result.fetchone()
        
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuário não encontrado ou inativo"
            )
        
        user = dict(user_row._mapping)
        
        # Criar novo access token
        new_token_data = {
            "sub": str(user['id']),
            "email": user['email'],
            "role": user['role'],
            "municipio_id": user['municipio_id']
        }
        
        access_token = AuthService.create_access_token(data=new_token_data)
        
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(user['id']),
            action="TOKEN_REFRESH",
            request=request,
            db=db
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro no refresh token: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.post("/logout")
async def logout(
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: DatabaseManager = Depends(get_database)
):
    """Endpoint de logout.
    
    Args:
        request: Request HTTP
        current_user: Usuário atual
        db: Sessão do banco de dados
        
    Returns:
        Mensagem de sucesso
    """
    try:
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(current_user['id']),
            action="LOGOUT",
            request=request,
            db=db
        )
        
        logger.info(f"Logout realizado para: {current_user['email']}")
        
        return {"message": "Logout realizado com sucesso"}
    
    except Exception as e:
        logger.error(f"Erro no logout: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Obtém informações do usuário atual.
    
    Args:
        current_user: Usuário atual
        
    Returns:
        Dados do usuário
    """
    return UserResponse(**current_user)


@router.post("/register", response_model=UserResponse)
async def register_user(
    request: Request,
    user_data: UserCreate,
    db: DatabaseManager = Depends(get_database),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Registra novo usuário (apenas admins).
    
    Args:
        request: Request HTTP
        user_data: Dados do usuário
        db: Sessão do banco de dados
        admin_user: Usuário administrador
        
    Returns:
        Dados do usuário criado
        
    Raises:
        HTTPException: Se dados são inválidos
    """
    try:
        # Validar força da senha
        password_errors = SecurityUtils.validate_password_strength(user_data.password)
        if password_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"password_errors": password_errors}
            )
        
        # Sanitizar dados de entrada
        user_data.nome = SecurityUtils.sanitize_input(user_data.nome)
        
        # Criar usuário
        new_user = await AuthService.create_user(user_data, db)
        
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(admin_user['id']),
            action="USER_CREATE",
            table_affected="users",
            record_id=str(new_user['id']),
            new_data={
                "email": new_user['email'],
                "nome": new_user['nome'],
                "role": new_user['role']
            },
            request=request,
            db=db
        )
        
        logger.info(f"Usuário criado: {new_user['email']} por {admin_user['email']}")
        
        return UserResponse(**new_user)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao registrar usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    db: DatabaseManager = Depends(get_database),
    manager_user: Dict[str, Any] = Depends(require_manager_or_admin)
):
    """Lista usuários (managers e admins).
    
    Args:
        skip: Número de registros para pular
        limit: Limite de registros
        db: Sessão do banco de dados
        manager_user: Usuário manager ou admin
        
    Returns:
        Lista de usuários
    """
    try:
        query = text("""
            SELECT id, email, nome, role, municipio_id, ativo, created_at, ultimo_login
            FROM users 
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :skip
        """)
        
        result = await db.execute(query, {"limit": limit, "skip": skip})
        users = [dict(row._mapping) for row in result.fetchall()]
        
        return [UserResponse(**user) for user in users]
    
    except Exception as e:
        logger.error(f"Erro ao listar usuários: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    request: Request,
    user_update: Dict[str, Any],
    db: DatabaseManager = Depends(get_database),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Atualiza usuário (apenas admins).
    
    Args:
        user_id: ID do usuário
        request: Request HTTP
        user_update: Dados para atualizar
        db: Sessão do banco de dados
        admin_user: Usuário administrador
        
    Returns:
        Dados do usuário atualizado
        
    Raises:
        HTTPException: Se usuário não encontrado
    """
    try:
        # Buscar usuário atual
        query = text("""
            SELECT id, email, nome, role, municipio_id, ativo, created_at, ultimo_login
            FROM users 
            WHERE id = :user_id
        """)
        
        result = await db.execute(query, {"user_id": user_id})
        user_row = result.fetchone()
        
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        old_user_data = dict(user_row._mapping)
        
        # Campos permitidos para atualização
        allowed_fields = ['nome', 'role', 'municipio_id', 'ativo']
        update_fields = {}
        
        for field, value in user_update.items():
            if field in allowed_fields:
                if field == 'nome':
                    value = SecurityUtils.sanitize_input(value)
                update_fields[field] = value
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nenhum campo válido para atualização"
            )
        
        # Construir query de atualização
        set_clause = ", ".join([f"{field} = :{field}" for field in update_fields.keys()])
        update_query = text(f"""
            UPDATE users 
            SET {set_clause}, updated_at = CURRENT_TIMESTAMP
            WHERE id = :user_id
            RETURNING id, email, nome, role, municipio_id, ativo, created_at, ultimo_login
        """)
        
        update_fields['user_id'] = user_id
        result = await db.execute(update_query, update_fields)
        await db.commit()
        
        updated_user = dict(result.fetchone()._mapping)
        
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(admin_user['id']),
            action="USER_UPDATE",
            table_affected="users",
            record_id=user_id,
            old_data=old_user_data,
            new_data=updated_user,
            request=request,
            db=db
        )
        
        logger.info(f"Usuário atualizado: {updated_user['email']} por {admin_user['email']}")
        
        return UserResponse(**updated_user)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao atualizar usuário: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    request: Request,
    db: DatabaseManager = Depends(get_database),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Desativa usuário (soft delete - apenas admins).
    
    Args:
        user_id: ID do usuário
        request: Request HTTP
        db: Sessão do banco de dados
        admin_user: Usuário administrador
        
    Returns:
        Mensagem de sucesso
        
    Raises:
        HTTPException: Se usuário não encontrado
    """
    try:
        # Verificar se usuário existe
        query = text("SELECT id, email, nome FROM users WHERE id = :user_id")
        result = await db.execute(query, {"user_id": user_id})
        user_row = result.fetchone()
        
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        user_data = dict(user_row._mapping)
        
        # Não permitir que admin delete a si mesmo
        if user_id == str(admin_user['id']):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Não é possível desativar sua própria conta"
            )
        
        # Desativar usuário (soft delete)
        update_query = text("""
            UPDATE users 
            SET ativo = FALSE, updated_at = CURRENT_TIMESTAMP
            WHERE id = :user_id
        """)
        
        await db.execute(update_query, {"user_id": user_id})
        await db.commit()
        
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(admin_user['id']),
            action="USER_DELETE",
            table_affected="users",
            record_id=user_id,
            old_data=user_data,
            request=request,
            db=db
        )
        
        logger.info(f"Usuário desativado: {user_data['email']} por {admin_user['email']}")
        
        return {"message": "Usuário desativado com sucesso"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao desativar usuário: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.post("/change-password")
async def change_password(
    request: Request,
    password_data: Dict[str, str],
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: DatabaseManager = Depends(get_database)
):
    """Altera senha do usuário.
    
    Args:
        request: Request HTTP
        password_data: Dados da senha (current_password, new_password)
        current_user: Usuário atual
        db: Sessão do banco de dados
        
    Returns:
        Mensagem de sucesso
        
    Raises:
        HTTPException: Se senha atual é incorreta
    """
    try:
        current_password = password_data.get('current_password')
        new_password = password_data.get('new_password')
        
        if not current_password or not new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Senha atual e nova senha são obrigatórias"
            )
        
        # Buscar hash da senha atual
        query = text("SELECT password_hash FROM users WHERE id = :user_id")
        result = await db.execute(query, {"user_id": current_user['id']})
        user_row = result.fetchone()
        
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        # Verificar senha atual
        if not AuthService.verify_password(current_password, user_row[0]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Senha atual incorreta"
            )
        
        # Validar nova senha
        password_errors = SecurityUtils.validate_password_strength(new_password)
        if password_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"password_errors": password_errors}
            )
        
        # Atualizar senha
        new_password_hash = AuthService.hash_password(new_password)
        
        update_query = text("""
            UPDATE users 
            SET password_hash = :password_hash, updated_at = CURRENT_TIMESTAMP
            WHERE id = :user_id
        """)
        
        await db.execute(update_query, {
            "password_hash": new_password_hash,
            "user_id": current_user['id']
        })
        await db.commit()
        
        # Log de auditoria
        await AuditMiddleware.log_action(
            user_id=str(current_user['id']),
            action="PASSWORD_CHANGE",
            table_affected="users",
            record_id=str(current_user['id']),
            request=request,
            db=db
        )
        
        logger.info(f"Senha alterada para: {current_user['email']}")
        
        return {"message": "Senha alterada com sucesso"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao alterar senha: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.get("/audit-logs")
async def get_audit_logs(
    skip: int = 0,
    limit: int = 100,
    user_id: str = None,
    action: str = None,
    db: DatabaseManager = Depends(get_database),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Obtém logs de auditoria (apenas admins).
    
    Args:
        skip: Número de registros para pular
        limit: Limite de registros
        user_id: Filtrar por usuário
        action: Filtrar por ação
        db: Sessão do banco de dados
        admin_user: Usuário administrador
        
    Returns:
        Lista de logs de auditoria
    """
    try:
        where_conditions = []
        params = {"limit": limit, "skip": skip}
        
        if user_id:
            where_conditions.append("user_id = :user_id")
            params["user_id"] = user_id
        
        if action:
            where_conditions.append("acao ILIKE :action")
            params["action"] = f"%{action}%"
        
        where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        query = text(f"""
            SELECT al.*, u.email as user_email, u.nome as user_nome
            FROM audit_logs al
            LEFT JOIN users u ON al.user_id = u.id
            {where_clause}
            ORDER BY al.created_at DESC
            LIMIT :limit OFFSET :skip
        """)
        
        result = await db.execute(query, params)
        logs = [dict(row._mapping) for row in result.fetchall()]
        
        return logs
    
    except Exception as e:
        logger.error(f"Erro ao obter logs de auditoria: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )