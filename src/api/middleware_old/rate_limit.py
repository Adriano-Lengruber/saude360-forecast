# =============================================================================
# SAÚDE360 FORECAST - RATE LIMITING MIDDLEWARE
# =============================================================================

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from loguru import logger
import time
import os
from typing import Dict, Tuple, Callable
from collections import defaultdict, deque


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting HTTP requests."""

    def __init__(
        self,
        app,
        requests_per_minute: int = None,
        requests_per_hour: int = None,
        burst_limit: int = None
    ):
        super().__init__(app)
        
        # Get rate limits from environment or use defaults
        self.requests_per_minute = requests_per_minute or int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
        self.requests_per_hour = requests_per_hour or int(os.getenv("RATE_LIMIT_PER_HOUR", "1000"))
        self.burst_limit = burst_limit or int(os.getenv("RATE_LIMIT_BURST", "10"))
        
        # Storage for rate limiting data
        # Format: {client_ip: deque([(timestamp, endpoint), ...])}
        self.request_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=self.requests_per_hour))
        
        # Burst protection: {client_ip: [(timestamp, count), ...]}
        self.burst_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        
        # Whitelist for internal services
        self.whitelist = set(os.getenv("RATE_LIMIT_WHITELIST", "127.0.0.1,localhost").split(","))
        
        logger.info(
            f"Rate limiting enabled: {self.requests_per_minute}/min, "
            f"{self.requests_per_hour}/hour, burst: {self.burst_limit}"
        )

    async def dispatch(self, request: Request, call_next: Callable):
        """Process request with rate limiting."""
        client_ip = self._get_client_ip(request)
        
        # Skip rate limiting for whitelisted IPs
        if client_ip in self.whitelist:
            return await call_next(request)
        
        # Skip rate limiting for health checks
        if request.url.path in ["/", "/api/v1/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        current_time = time.time()
        endpoint = f"{request.method} {request.url.path}"
        
        try:
            # Check rate limits
            if self._is_rate_limited(client_ip, current_time, endpoint):
                return self._create_rate_limit_response(client_ip, current_time)
            
            # Record the request
            self._record_request(client_ip, current_time, endpoint)
            
            # Process the request
            response = await call_next(request)
            
            # Add rate limit headers to response
            self._add_rate_limit_headers(response, client_ip, current_time)
            
            return response
            
        except Exception as e:
            logger.error(f"Rate limiting error for {client_ip}: {e}")
            # If rate limiting fails, allow the request to proceed
            return await call_next(request)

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
        
        return "unknown"

    def _is_rate_limited(self, client_ip: str, current_time: float, endpoint: str) -> bool:
        """Check if client is rate limited."""
        # Check burst limit (requests in last 10 seconds)
        if self._check_burst_limit(client_ip, current_time):
            logger.warning(f"Burst limit exceeded for {client_ip}")
            return True
        
        # Check per-minute limit
        if self._check_minute_limit(client_ip, current_time):
            logger.warning(f"Per-minute limit exceeded for {client_ip}")
            return True
        
        # Check per-hour limit
        if self._check_hour_limit(client_ip, current_time):
            logger.warning(f"Per-hour limit exceeded for {client_ip}")
            return True
        
        return False

    def _check_burst_limit(self, client_ip: str, current_time: float) -> bool:
        """Check burst limit (10 seconds window)."""
        burst_window = 10  # seconds
        cutoff_time = current_time - burst_window
        
        # Clean old entries
        burst_history = self.burst_history[client_ip]
        while burst_history and burst_history[0][0] < cutoff_time:
            burst_history.popleft()
        
        # Count requests in burst window
        recent_requests = len(burst_history)
        return recent_requests >= self.burst_limit

    def _check_minute_limit(self, client_ip: str, current_time: float) -> bool:
        """Check per-minute limit."""
        minute_window = 60  # seconds
        cutoff_time = current_time - minute_window
        
        request_history = self.request_history[client_ip]
        recent_requests = sum(1 for timestamp, _ in request_history if timestamp >= cutoff_time)
        
        return recent_requests >= self.requests_per_minute

    def _check_hour_limit(self, client_ip: str, current_time: float) -> bool:
        """Check per-hour limit."""
        hour_window = 3600  # seconds
        cutoff_time = current_time - hour_window
        
        request_history = self.request_history[client_ip]
        recent_requests = sum(1 for timestamp, _ in request_history if timestamp >= cutoff_time)
        
        return recent_requests >= self.requests_per_hour

    def _record_request(self, client_ip: str, current_time: float, endpoint: str) -> None:
        """Record a request for rate limiting."""
        # Record in main history
        self.request_history[client_ip].append((current_time, endpoint))
        
        # Record in burst history
        self.burst_history[client_ip].append((current_time, 1))

    def _create_rate_limit_response(self, client_ip: str, current_time: float) -> JSONResponse:
        """Create rate limit exceeded response."""
        # Calculate retry after time
        retry_after = self._calculate_retry_after(client_ip, current_time)
        
        response = JSONResponse(
            status_code=429,
            content={
                "error": True,
                "message": "Rate limit exceeded",
                "status_code": 429,
                "retry_after": retry_after,
                "timestamp": current_time
            }
        )
        
        response.headers["Retry-After"] = str(retry_after)
        response.headers["X-RateLimit-Limit-Minute"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Limit-Hour"] = str(self.requests_per_hour)
        response.headers["X-RateLimit-Remaining-Minute"] = "0"
        response.headers["X-RateLimit-Remaining-Hour"] = "0"
        
        return response

    def _calculate_retry_after(self, client_ip: str, current_time: float) -> int:
        """Calculate retry after time in seconds."""
        # Find the oldest request that would need to expire
        request_history = self.request_history[client_ip]
        
        if not request_history:
            return 60  # Default to 1 minute
        
        # Check minute limit
        minute_cutoff = current_time - 60
        minute_requests = [(ts, ep) for ts, ep in request_history if ts >= minute_cutoff]
        
        if len(minute_requests) >= self.requests_per_minute:
            oldest_in_minute = min(minute_requests, key=lambda x: x[0])[0]
            return max(1, int(oldest_in_minute + 60 - current_time))
        
        # Check hour limit
        hour_cutoff = current_time - 3600
        hour_requests = [(ts, ep) for ts, ep in request_history if ts >= hour_cutoff]
        
        if len(hour_requests) >= self.requests_per_hour:
            oldest_in_hour = min(hour_requests, key=lambda x: x[0])[0]
            return max(1, int(oldest_in_hour + 3600 - current_time))
        
        return 60  # Default

    def _add_rate_limit_headers(self, response, client_ip: str, current_time: float) -> None:
        """Add rate limit headers to response."""
        try:
            # Calculate remaining requests
            remaining_minute = self._get_remaining_requests(client_ip, current_time, 60, self.requests_per_minute)
            remaining_hour = self._get_remaining_requests(client_ip, current_time, 3600, self.requests_per_hour)
            
            response.headers["X-RateLimit-Limit-Minute"] = str(self.requests_per_minute)
            response.headers["X-RateLimit-Limit-Hour"] = str(self.requests_per_hour)
            response.headers["X-RateLimit-Remaining-Minute"] = str(remaining_minute)
            response.headers["X-RateLimit-Remaining-Hour"] = str(remaining_hour)
            
        except Exception as e:
            logger.warning(f"Error adding rate limit headers: {e}")

    def _get_remaining_requests(self, client_ip: str, current_time: float, window: int, limit: int) -> int:
        """Get remaining requests for a time window."""
        cutoff_time = current_time - window
        request_history = self.request_history[client_ip]
        recent_requests = sum(1 for timestamp, _ in request_history if timestamp >= cutoff_time)
        return max(0, limit - recent_requests)