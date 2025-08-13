# =============================================================================
# SAÚDE360 FORECAST - LOGGING MIDDLEWARE
# =============================================================================

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger
import time
import json
from typing import Callable


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging HTTP requests and responses."""

    def __init__(self, app, log_requests: bool = True, log_responses: bool = True):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process HTTP request and response logging."""
        start_time = time.time()
        
        # Log request
        if self.log_requests:
            await self._log_request(request)
        
        # Process request
        try:
            response = await call_next(request)
        except Exception as e:
            # Log error
            process_time = time.time() - start_time
            logger.error(
                f"Request failed: {request.method} {request.url.path} - "
                f"Error: {str(e)} - Duration: {process_time:.3f}s"
            )
            raise
        
        # Log response
        if self.log_responses:
            process_time = time.time() - start_time
            await self._log_response(request, response, process_time)
        
        return response

    async def _log_request(self, request: Request) -> None:
        """Log incoming request details."""
        try:
            # Get client info
            client_ip = self._get_client_ip(request)
            user_agent = request.headers.get("user-agent", "Unknown")
            
            # Get request body for POST/PUT requests (if not too large)
            body_info = ""
            if request.method in ["POST", "PUT", "PATCH"]:
                content_length = request.headers.get("content-length")
                if content_length and int(content_length) < 10000:  # Log only if < 10KB
                    try:
                        body = await request.body()
                        if body:
                            body_info = f" - Body size: {len(body)} bytes"
                    except Exception:
                        body_info = " - Body: [Could not read]"
            
            logger.info(
                f"Request: {request.method} {request.url.path} - "
                f"Client: {client_ip} - User-Agent: {user_agent[:100]}{body_info}"
            )
            
        except Exception as e:
            logger.warning(f"Error logging request: {e}")

    async def _log_response(self, request: Request, response: Response, process_time: float) -> None:
        """Log response details."""
        try:
            # Determine log level based on status code
            status_code = response.status_code
            if status_code >= 500:
                log_level = "error"
            elif status_code >= 400:
                log_level = "warning"
            else:
                log_level = "info"
            
            # Get response size
            response_size = ""
            if hasattr(response, 'headers') and 'content-length' in response.headers:
                response_size = f" - Size: {response.headers['content-length']} bytes"
            
            # Log response
            log_message = (
                f"Response: {request.method} {request.url.path} - "
                f"Status: {status_code} - Duration: {process_time:.3f}s{response_size}"
            )
            
            if log_level == "error":
                logger.error(log_message)
            elif log_level == "warning":
                logger.warning(log_message)
            else:
                logger.info(log_message)
                
        except Exception as e:
            logger.warning(f"Error logging response: {e}")

    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address from request."""
        # Check for forwarded headers (for reverse proxy setups)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if request.client:
            return request.client.host
        
        return "Unknown"