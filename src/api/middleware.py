"""Middleware de segurança para a API Saúde360 Forecast.

Este módulo implementa middleware para CORS, rate limiting, logging de requisições,
segurança de headers e monitoramento de performance.
"""

import logging
import time
import json
from typing import Callable, Dict, Any, Optional
from datetime import datetime

from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import JSONResponse

from .auth import rate_limiter

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware para adicionar headers de segurança."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição e adiciona headers de segurança.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response com headers de segurança
        """
        response = await call_next(request)
        
        # Headers de segurança
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' https:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none';"
            ),
            "Permissions-Policy": (
                "geolocation=(), "
                "microphone=(), "
                "camera=(), "
                "payment=(), "
                "usb=(), "
                "magnetometer=(), "
                "gyroscope=(), "
                "speaker=()"
            )
        }
        
        for header, value in security_headers.items():
            response.headers[header] = value
        
        # Remover headers que podem vazar informações
        if "Server" in response.headers:
            del response.headers["Server"]
        if "X-Powered-By" in response.headers:
            del response.headers["X-Powered-By"]
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware para rate limiting."""
    
    def __init__(self, app, calls: int = 100, period: int = 60):
        """Inicializa middleware de rate limiting.
        
        Args:
            app: Aplicação FastAPI
            calls: Número de chamadas permitidas
            period: Período em segundos
        """
        super().__init__(app)
        self.calls = calls
        self.period = period
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição com rate limiting.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response ou erro de rate limit
        """
        # Obter identificador do cliente
        client_ip = request.client.host if request.client else "unknown"
        
        # Verificar rate limit
        if not rate_limiter.is_allowed(f"api_{client_ip}", self.calls, self.period):
            logger.warning(f"Rate limit excedido para IP: {client_ip}")
            
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Máximo de {self.calls} requisições por {self.period} segundos",
                    "retry_after": self.period
                },
                headers={"Retry-After": str(self.period)}
            )
        
        response = await call_next(request)
        
        # Adicionar headers de rate limit
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        response.headers["X-RateLimit-Period"] = str(self.period)
        
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware para logging de requisições."""
    
    def __init__(self, app, log_body: bool = False):
        """Inicializa middleware de logging.
        
        Args:
            app: Aplicação FastAPI
            log_body: Se deve logar corpo das requisições
        """
        super().__init__(app)
        self.log_body = log_body
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição com logging.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response com logging
        """
        start_time = time.time()
        
        # Informações da requisição
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        
        # Log da requisição
        request_info = {
            "timestamp": datetime.utcnow().isoformat(),
            "method": request.method,
            "url": str(request.url),
            "client_ip": client_ip,
            "user_agent": user_agent,
            "headers": dict(request.headers)
        }
        
        # Logar corpo da requisição se habilitado (cuidado com dados sensíveis)
        if self.log_body and request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                if body:
                    # Não logar senhas ou tokens
                    body_str = body.decode('utf-8')
                    if 'password' not in body_str.lower() and 'token' not in body_str.lower():
                        request_info["body"] = body_str[:1000]  # Limitar tamanho
            except Exception:
                pass
        
        logger.info(f"Request: {request.method} {request.url.path} from {client_ip}")
        
        # Processar requisição
        try:
            response = await call_next(request)
            
            # Calcular tempo de processamento
            process_time = time.time() - start_time
            
            # Log da resposta
            response_info = {
                "status_code": response.status_code,
                "process_time": round(process_time, 4),
                "response_size": len(response.body) if hasattr(response, 'body') else 0
            }
            
            # Adicionar header de tempo de processamento
            response.headers["X-Process-Time"] = str(process_time)
            
            # Log baseado no status
            if response.status_code >= 400:
                logger.warning(
                    f"Response: {response.status_code} for {request.method} {request.url.path} "
                    f"in {process_time:.4f}s"
                )
            else:
                logger.info(
                    f"Response: {response.status_code} for {request.method} {request.url.path} "
                    f"in {process_time:.4f}s"
                )
            
            return response
        
        except Exception as e:
            process_time = time.time() - start_time
            
            logger.error(
                f"Error processing {request.method} {request.url.path}: {str(e)} "
                f"in {process_time:.4f}s"
            )
            
            raise


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware para tratamento de erros."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição com tratamento de erros.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response ou erro tratado
        """
        try:
            response = await call_next(request)
            return response
        
        except HTTPException:
            # Re-raise HTTPExceptions (já tratadas)
            raise
        
        except Exception as e:
            logger.error(f"Erro não tratado: {str(e)}", exc_info=True)
            
            # Retornar erro genérico (não vazar informações)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal Server Error",
                    "message": "Ocorreu um erro interno no servidor",
                    "timestamp": datetime.utcnow().isoformat()
                }
            )


class HealthCheckMiddleware(BaseHTTPMiddleware):
    """Middleware para health checks."""
    
    def __init__(self, app, health_path: str = "/health"):
        """Inicializa middleware de health check.
        
        Args:
            app: Aplicação FastAPI
            health_path: Caminho do health check
        """
        super().__init__(app)
        self.health_path = health_path
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição com health check rápido.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response de health check ou normal
        """
        # Health check rápido sem autenticação
        if request.url.path == self.health_path and request.method == "GET":
            return JSONResponse(
                content={
                    "status": "healthy",
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": "1.0.0"
                }
            )
        
        return await call_next(request)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware para coleta de métricas."""
    
    def __init__(self, app):
        """Inicializa middleware de métricas.
        
        Args:
            app: Aplicação FastAPI
        """
        super().__init__(app)
        self.metrics = {
            "requests_total": 0,
            "requests_by_method": {},
            "requests_by_status": {},
            "response_times": [],
            "errors_total": 0
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Processa requisição coletando métricas.
        
        Args:
            request: Requisição HTTP
            call_next: Próximo middleware/handler
            
        Returns:
            Response com métricas coletadas
        """
        start_time = time.time()
        
        # Incrementar contador de requisições
        self.metrics["requests_total"] += 1
        
        # Contar por método
        method = request.method
        self.metrics["requests_by_method"][method] = (
            self.metrics["requests_by_method"].get(method, 0) + 1
        )
        
        try:
            response = await call_next(request)
            
            # Calcular tempo de resposta
            response_time = time.time() - start_time
            self.metrics["response_times"].append(response_time)
            
            # Manter apenas últimas 1000 medições
            if len(self.metrics["response_times"]) > 1000:
                self.metrics["response_times"] = self.metrics["response_times"][-1000:]
            
            # Contar por status
            status_code = response.status_code
            self.metrics["requests_by_status"][status_code] = (
                self.metrics["requests_by_status"].get(status_code, 0) + 1
            )
            
            # Contar erros
            if status_code >= 400:
                self.metrics["errors_total"] += 1
            
            return response
        
        except Exception as e:
            self.metrics["errors_total"] += 1
            raise
    
    def get_metrics(self) -> Dict[str, Any]:
        """Obtém métricas coletadas.
        
        Returns:
            Dicionário com métricas
        """
        response_times = self.metrics["response_times"]
        
        metrics = self.metrics.copy()
        
        if response_times:
            metrics["avg_response_time"] = sum(response_times) / len(response_times)
            metrics["min_response_time"] = min(response_times)
            metrics["max_response_time"] = max(response_times)
        else:
            metrics["avg_response_time"] = 0
            metrics["min_response_time"] = 0
            metrics["max_response_time"] = 0
        
        # Remover lista de tempos (muito grande)
        del metrics["response_times"]
        
        return metrics


# Instância global de métricas
metrics_middleware = None


def setup_middleware(app):
    """Configura todos os middlewares da aplicação.
    
    Args:
        app: Aplicação FastAPI
    """
    global metrics_middleware
    
    # Middleware de métricas (primeiro para capturar tudo)
    metrics_middleware = MetricsMiddleware(app)
    app.add_middleware(BaseHTTPMiddleware, dispatch=metrics_middleware.dispatch)
    
    # Middleware de health check (rápido)
    app.add_middleware(HealthCheckMiddleware)
    
    # Middleware de tratamento de erros
    app.add_middleware(ErrorHandlingMiddleware)
    
    # Middleware de logging
    app.add_middleware(RequestLoggingMiddleware, log_body=False)
    
    # Middleware de rate limiting
    app.add_middleware(RateLimitMiddleware, calls=100, period=60)
    
    # Middleware de headers de segurança
    app.add_middleware(SecurityHeadersMiddleware)
    
    # Middleware de compressão
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Middleware de sessões
    app.add_middleware(
        SessionMiddleware,
        secret_key="sua-chave-secreta-para-sessoes-mude-em-producao",
        max_age=3600,  # 1 hora
        same_site="lax",
        https_only=False  # Mudar para True em produção
    )
    
    # Middleware de CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:8501",  # Streamlit
            "http://127.0.0.1:3000",
            "http://127.0.0.1:8501",
            "https://saude360.gov.br",  # Produção
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Requested-With",
            "Accept",
            "Origin",
            "User-Agent",
            "DNT",
            "Cache-Control",
            "X-Mx-ReqToken",
            "Keep-Alive",
            "X-Requested-With",
            "If-Modified-Since",
        ],
        expose_headers=[
            "X-Process-Time",
            "X-RateLimit-Limit",
            "X-RateLimit-Period",
        ]
    )
    
    # Middleware de hosts confiáveis (produção)
    # app.add_middleware(
    #     TrustedHostMiddleware,
    #     allowed_hosts=["saude360.gov.br", "*.saude360.gov.br"]
    # )
    
    logger.info("Middleware configurado com sucesso")


def get_metrics() -> Dict[str, Any]:
    """Obtém métricas da aplicação.
    
    Returns:
        Dicionário com métricas ou None se não disponível
    """
    if metrics_middleware:
        return metrics_middleware.get_metrics()
    return None