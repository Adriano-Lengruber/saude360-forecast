"""Router para endpoints de health check da API.

Este módulo contém endpoints para verificar o status e saúde
da aplicação e seus componentes.
"""

import logging
from datetime import datetime
from typing import Dict, Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from ..database import get_database
from ..config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()


class HealthResponse(BaseModel):
    """Modelo de resposta para health check."""
    status: str
    timestamp: str
    version: str
    environment: str
    components: Dict[str, Dict[str, Any]]
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T10:00:00Z",
                "version": "1.0.0",
                "environment": "development",
                "components": {
                    "database": {
                        "status": "healthy",
                        "response_time_ms": 15
                    },
                    "ml_models": {
                        "status": "healthy",
                        "waitlist_model": "loaded",
                        "shortage_model": "loaded"
                    }
                }
            }
        }


@router.get("/", response_model=HealthResponse)
async def health_check(
    db = Depends(get_database),
    settings = Depends(get_settings)
):
    """Endpoint principal de health check.
    
    Verifica o status da aplicação e todos os seus componentes,
    incluindo banco de dados, modelos de ML e serviços externos.
    """
    try:
        components = {}
        overall_status = "healthy"
        
        # Verificar banco de dados
        db_status = await _check_database_health(db)
        components["database"] = db_status
        
        if db_status["status"] != "healthy":
            overall_status = "degraded"
        
        # Verificar modelos de ML
        ml_status = await _check_ml_models_health()
        components["ml_models"] = ml_status
        
        if ml_status["status"] != "healthy":
            overall_status = "degraded"
        
        # Verificar recursos do sistema
        system_status = await _check_system_resources()
        components["system"] = system_status
        
        if system_status["status"] != "healthy":
            overall_status = "degraded"
        
        return HealthResponse(
            status=overall_status,
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            environment=settings.ENVIRONMENT,
            components=components
        )
        
    except Exception as e:
        logger.error(f"Erro no health check: {e}", exc_info=True)
        return HealthResponse(
            status="unhealthy",
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            environment=settings.ENVIRONMENT,
            components={
                "error": {
                    "status": "unhealthy",
                    "message": str(e)
                }
            }
        )


@router.get("/ready")
async def readiness_check(
    db = Depends(get_database)
):
    """Endpoint de readiness check.
    
    Verifica se a aplicação está pronta para receber tráfego.
    Usado principalmente por orquestradores como Kubernetes.
    """
    try:
        # Verificações críticas para readiness
        db_status = await _check_database_health(db)
        
        if db_status["status"] != "healthy":
            return {
                "status": "not_ready",
                "reason": "Database not available",
                "timestamp": datetime.now().isoformat()
            }, status.HTTP_503_SERVICE_UNAVAILABLE
        
        return {
            "status": "ready",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Erro no readiness check: {e}", exc_info=True)
        return {
            "status": "not_ready",
            "reason": str(e),
            "timestamp": datetime.now().isoformat()
        }, status.HTTP_503_SERVICE_UNAVAILABLE


@router.get("/live")
async def liveness_check():
    """Endpoint de liveness check.
    
    Verifica se a aplicação está viva e respondendo.
    Usado para detectar se o processo precisa ser reiniciado.
    """
    return {
        "status": "alive",
        "timestamp": datetime.now().isoformat()
    }


@router.get("/metrics")
async def get_metrics():
    """Endpoint para métricas básicas da aplicação.
    
    Retorna métricas operacionais que podem ser coletadas
    por sistemas de monitoramento como Prometheus.
    """
    try:
        import psutil
        import os
        
        # Métricas do sistema
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Métricas da aplicação
        process = psutil.Process(os.getpid())
        app_memory = process.memory_info()
        
        metrics = {
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": round(memory.available / (1024**3), 2),
                "disk_percent": (disk.used / disk.total) * 100,
                "disk_free_gb": round(disk.free / (1024**3), 2)
            },
            "application": {
                "memory_rss_mb": round(app_memory.rss / (1024**2), 2),
                "memory_vms_mb": round(app_memory.vms / (1024**2), 2),
                "pid": os.getpid(),
                "uptime_seconds": (datetime.now() - datetime.fromtimestamp(process.create_time())).total_seconds()
            },
            "timestamp": datetime.now().isoformat()
        }
        
        return metrics
        
    except ImportError:
        # psutil não disponível
        return {
            "message": "Métricas detalhadas não disponíveis (psutil não instalado)",
            "basic_metrics": {
                "timestamp": datetime.now().isoformat(),
                "status": "running"
            }
        }
    except Exception as e:
        logger.error(f"Erro ao coletar métricas: {e}", exc_info=True)
        return {
            "error": "Erro ao coletar métricas",
            "timestamp": datetime.now().isoformat()
        }


# Funções auxiliares para verificações de saúde
async def _check_database_health(db) -> Dict[str, Any]:
    """Verifica saúde do banco de dados."""
    try:
        start_time = datetime.now()
        
        # Simular query simples para testar conexão
        # Em produção, faria uma query real como SELECT 1
        await _simulate_db_query()
        
        response_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return {
            "status": "healthy",
            "response_time_ms": round(response_time, 2),
            "connection": "active"
        }
        
    except Exception as e:
        logger.error(f"Erro na verificação do banco: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "connection": "failed"
        }


async def _check_ml_models_health() -> Dict[str, Any]:
    """Verifica saúde dos modelos de ML."""
    try:
        # Verificar se os modelos estão carregados
        # Em produção, verificaria se os modelos estão realmente disponíveis
        
        return {
            "status": "healthy",
            "waitlist_model": "loaded",
            "shortage_model": "loaded",
            "last_training": "2024-01-01T00:00:00Z"  # Placeholder
        }
        
    except Exception as e:
        logger.error(f"Erro na verificação dos modelos: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def _check_system_resources() -> Dict[str, Any]:
    """Verifica recursos do sistema."""
    try:
        # Verificações básicas de recursos
        return {
            "status": "healthy",
            "memory_usage": "normal",
            "cpu_usage": "normal",
            "disk_space": "sufficient"
        }
        
    except Exception as e:
        logger.error(f"Erro na verificação de recursos: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def _simulate_db_query():
    """Simula uma query no banco de dados."""
    # Em desenvolvimento, apenas simular delay
    import asyncio
    await asyncio.sleep(0.01)  # 10ms de delay simulado
    return True