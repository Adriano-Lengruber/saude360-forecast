"""API principal do Saúde360 Forecast.

Esta é a aplicação FastAPI principal que integra todos os componentes:
- Autenticação e autorização
- Endpoints de previsão e simulação
- Middleware de segurança
- Documentação automática
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from .database import DatabaseManager, get_database
from .auth import get_current_user
from .middleware import SecurityHeadersMiddleware, RateLimitMiddleware, RequestLoggingMiddleware
from .routers import auth, forecast, simulation

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Instância global do gerenciador de banco
db_manager = None

# Configurar templates
templates = Jinja2Templates(directory="api/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia o ciclo de vida da aplicação.
    
    Args:
        app: Instância da aplicação FastAPI
    """
    global db_manager
    
    # Startup
    logger.info("Iniciando Saúde360 Forecast API...")
    
    try:
        # Para MVP, vamos funcionar sem banco de dados
        logger.info("Modo MVP: funcionando sem banco de dados")
        logger.info("API iniciada com sucesso")
        
    except Exception as e:
        logger.error(f"Erro durante inicialização: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Finalizando Saúde360 Forecast API...")
    
    try:
        logger.info("Finalizando modo MVP")
    except Exception as e:
        logger.error(f"Erro durante finalização: {e}")
    
    logger.info("API finalizada")


# Criar aplicação FastAPI
app = FastAPI(
    title="Saúde360 Forecast API",
    description="""
    API para previsão de filas do SUS e análise de risco de desabastecimento de medicamentos.
    
    ## Funcionalidades
    
    * **Autenticação**: Sistema completo de autenticação JWT
    * **Previsão de Filas**: Modelos de ML para prever tempos de espera
    * **Análise de Desabastecimento**: Previsão de riscos na cadeia de suprimentos
    * **Simulações What-If**: Cenários hipotéticos para planejamento
    * **Dados Públicos**: Integração com fontes do SUS e ANVISA
    
    ## Autenticação
    
    A API utiliza tokens JWT para autenticação. Para acessar endpoints protegidos:
    
    1. Faça login em `/auth/login` com suas credenciais
    2. Use o token retornado no header `Authorization: Bearer <token>`
    3. Tokens expiram em 30 minutos, use `/auth/refresh` para renovar
    
    ## Rate Limiting
    
    * 100 requisições por minuto por IP
    * Headers `X-RateLimit-Limit` e `X-RateLimit-Period` informam os limites
    * Status 429 quando limite excedido
    
    ## Monitoramento
    
    * `/health` - Status da API
    * `/metrics` - Métricas de performance (requer autenticação)
    """,
    version="1.0.0",
    contact={
        "name": "Equipe Saúde360",
        "email": "contato@saude360.gov.br",
        "url": "https://saude360.gov.br"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT"
    },
    openapi_tags=[
        {
            "name": "auth",
            "description": "Autenticação e gerenciamento de usuários"
        },
        {
            "name": "forecast",
            "description": "Previsões de filas e desabastecimento"
        },
        {
            "name": "simulation",
            "description": "Simulações what-if e cenários"
        },
        {
            "name": "monitoring",
            "description": "Monitoramento e métricas"
        }
    ],
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configurar middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware, calls=100, period=60)
app.add_middleware(RequestLoggingMiddleware, log_body=False)

# Incluir routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(forecast.router, prefix="/forecast", tags=["forecast"])
app.include_router(simulation.router, prefix="/simulation", tags=["simulation"])


@app.get("/docs-alt", response_class=HTMLResponse, include_in_schema=False)
async def alternative_docs():
    """Documentação alternativa da API (sem dependência de CDN)."""
    with open("api/templates/docs.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/", summary="Página inicial")
async def root():
    """Endpoint raiz da API.
    
    Returns:
        Informações básicas da API
    """
    return {
        "message": "Bem-vindo ao Saúde360 Forecast API",
        "version": "1.0.0",
        "description": "API para previsão de filas do SUS e análise de desabastecimento",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "endpoints": {
            "auth": "/auth",
            "forecast": "/forecast",
            "simulation": "/simulation"
        }
    }


@app.get("/health", tags=["monitoring"], summary="Health check")
async def health_check():
    """Verifica o status da API e dependências.
    
    Returns:
        Status da API e componentes
    """
    health_status = {
        "status": "healthy",
        "timestamp": "2024-01-15T10:00:00Z",
        "version": "1.0.0",
        "components": {
            "api": "healthy",
            "database": "unknown",
            "cache": "unknown"
        }
    }
    
    # Verificar banco de dados
    try:
        if db_manager and await db_manager.check_connection():
            health_status["components"]["database"] = "healthy"
        else:
            health_status["components"]["database"] = "unhealthy"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["components"]["database"] = "unhealthy"
        health_status["status"] = "degraded"
        logger.error(f"Erro no health check do banco: {e}")
    
    # Verificar cache (Redis) - implementar quando necessário
    health_status["components"]["cache"] = "not_configured"
    
    return health_status


@app.get("/metrics", tags=["monitoring"], summary="Métricas da API")
async def get_api_metrics(
    current_user: dict = Depends(get_current_user)
):
    """Obtém métricas de performance da API.
    
    Requer autenticação. Apenas usuários com role ADMIN ou MANAGER
    podem acessar métricas detalhadas.
    
    Args:
        current_user: Usuário autenticado
        
    Returns:
        Métricas de performance
        
    Raises:
        HTTPException: Se usuário não tem permissão
    """
    # Verificar permissão
    if current_user.role not in ["ADMIN", "MANAGER"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado. Apenas administradores podem ver métricas."
        )
    
    # Obter métricas
    metrics = {
        "requests_total": 0,
        "requests_per_second": 0.0,
        "average_response_time": 0.0,
        "error_rate": 0.0,
        "active_connections": 0
    }
    
    if not metrics:
        return {
            "message": "Métricas não disponíveis",
            "timestamp": "2024-01-15T10:00:00Z"
        }
    
    return {
        "metrics": metrics,
        "timestamp": "2024-01-15T10:00:00Z",
        "user": current_user.username
    }


@app.get("/info", tags=["monitoring"], summary="Informações do sistema")
async def system_info(
    current_user: dict = Depends(get_current_user)
):
    """Obtém informações do sistema.
    
    Args:
        current_user: Usuário autenticado
        
    Returns:
        Informações do sistema
    """
    return {
        "system": {
            "python_version": "3.11+",
            "fastapi_version": "0.104+",
            "environment": os.getenv("ENVIRONMENT", "development"),
            "debug": os.getenv("DEBUG", "false").lower() == "true"
        },
        "database": {
            "type": "PostgreSQL",
            "host": os.getenv("DB_HOST", "localhost"),
            "port": os.getenv("DB_PORT", "5432"),
            "database": os.getenv("DB_NAME", "saude360_forecast")
        },
        "features": {
            "queue_forecast": True,
            "shortage_analysis": True,
            "what_if_simulation": True,
            "data_connectors": True,
            "authentication": True,
            "rate_limiting": True,
            "monitoring": True
        },
        "user": {
            "username": current_user.username,
            "role": current_user.role,
            "active": current_user.is_active
        }
    }


@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handler para erros 404.
    
    Args:
        request: Requisição HTTP
        exc: Exceção
        
    Returns:
        Resposta JSON de erro
    """
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "message": "Endpoint não encontrado",
            "path": str(request.url.path),
            "method": request.method
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handler para erros 500.
    
    Args:
        request: Requisição HTTP
        exc: Exceção
        
    Returns:
        Resposta JSON de erro
    """
    logger.error(f"Erro interno: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "Erro interno do servidor",
            "timestamp": "2024-01-15T10:00:00Z"
        }
    )


def custom_openapi():
    """Gera documentação OpenAPI customizada.
    
    Returns:
        Schema OpenAPI customizado
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Saúde360 Forecast API",
        version="1.0.0",
        description="API para previsão de filas do SUS e análise de desabastecimento",
        routes=app.routes,
    )
    
    # Adicionar informações de segurança
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Token JWT obtido através do endpoint /auth/login"
        }
    }
    
    # Adicionar segurança global
    openapi_schema["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


if __name__ == "__main__":
    import uvicorn
    
    # Configuração para desenvolvimento
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        access_log=True
    )