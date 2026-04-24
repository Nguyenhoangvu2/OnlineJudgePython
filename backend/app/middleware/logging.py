# backend/app/core/middleware.py

from fastapi import Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import time
import logging
import json
from datetime import datetime
from uuid import uuid4
from typing import Optional, Dict, Any, List
from collections import defaultdict
import re

from app.config import settings

logger = logging.getLogger(__name__)


# ================= LOGGING MIDDLEWARE =================
class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Comprehensive request/response logging middleware.
    Logs all requests with timing and status information.
    """
    
    def __init__(
        self,
        app,
        log_request_body: bool = False,
        log_response_body: bool = False,
        max_body_length: int = 1000,
        sensitive_fields: List[str] = None
    ):
        super().__init__(app)
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.max_body_length = max_body_length
        self.sensitive_fields = sensitive_fields or [
            "password", "token", "refresh_token", "access_token", 
            "api_key", "secret", "authorization"
        ]

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid4())
        request.state.request_id = request_id
        request.state.start_time = time.time()

        # Log request
        await self._log_request(request, request_id)

        try:
            response = await call_next(request)
            execution_time = (time.time() - request.state.start_time) * 1000

            # Log response
            await self._log_response(request, response, execution_time, request_id)

            # Add tracking headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Execution-Time"] = f"{execution_time:.2f}ms"

            return response

        except Exception as e:
            execution_time = (time.time() - request.state.start_time) * 1000
            logger.exception(
                f"[{request_id}] Error processing request: {e}",
                extra={
                    "request_id": request_id,
                    "path": request.url.path,
                    "method": request.method,
                    "error": str(e),
                    "execution_time_ms": round(execution_time, 2),
                },
            )
            raise

    async def _log_request(self, request: Request, request_id: str):
        """Log incoming request details."""
        user_id = getattr(request.state, "user_id", None)
        client_ip = request.client.host if request.client else "unknown"
        
        user_agent = request.headers.get("user-agent", "unknown")
        
        log_data = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "client_ip": client_ip,
            "user_agent": user_agent,
            "user_id": user_id,
        }

        # Log request body (safe)
        if self.log_request_body and request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                # Store body for reuse
                await self._set_request_body(request, body)
                
                body_str = body.decode("utf-8", errors="ignore")[:self.max_body_length]
                body_str = self._mask_sensitive_data(body_str)
                log_data["body"] = body_str
            except Exception as e:
                log_data["body_error"] = str(e)

        logger.info(f"[{request_id}] → {request.method} {request.url.path}", extra=log_data)

    async def _set_request_body(self, request: Request, body: bytes):
        """Set request body for reuse by downstream."""
        async def receive():
            return {"type": "http.request", "body": body}
        request._receive = receive

    async def _log_response(self, request, response, execution_time, request_id):
        """Log response details."""
        log_data = {
            "request_id": request_id,
            "status_code": response.status_code,
            "execution_time_ms": round(execution_time, 2),
        }

        if response.status_code >= 500:
            logger.error(f"[{request_id}] ← {response.status_code}", extra=log_data)
        elif response.status_code >= 400:
            logger.warning(f"[{request_id}] ← {response.status_code}", extra=log_data)
        else:
            logger.info(f"[{request_id}] ← {response.status_code}", extra=log_data)

    def _mask_sensitive_data(self, text: str) -> str:
        """Mask sensitive fields in text."""
        for field in self.sensitive_fields:
            pattern = rf'"{field}"\s*:\s*"[^"]*"'
            text = re.sub(pattern, f'"{field}": "***"', text, flags=re.IGNORECASE)
            
            pattern = rf'{field}=[^&\s]+'
            text = re.sub(pattern, f'{field}=***', text, flags=re.IGNORECASE)
        
        return text


# ================= PERFORMANCE MIDDLEWARE =================
class PerformanceMiddleware(BaseHTTPMiddleware):
    """Track and log slow requests."""
    
    def __init__(self, app, slow_threshold_ms: int = 1000):
        super().__init__(app)
        self.slow_threshold_ms = slow_threshold_ms

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = (time.time() - start) * 1000

        if duration > self.slow_threshold_ms:
            logger.warning(
                f"⚠️ Slow request: {request.method} {request.url.path} "
                f"took {duration:.2f}ms"
            )

        response.headers["X-Execution-Time"] = f"{duration:.2f}ms"
        return response


# ================= IP-BASED RATE LIMITING MIDDLEWARE =================
class IPRateLimitMiddleware(BaseHTTPMiddleware):
    """
    IP-based rate limiting middleware (in-memory).
    Use Redis version for production.
    """
    
    def __init__(
        self, 
        app, 
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000,
        whitelist_ips: List[str] = None
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.whitelist_ips = set(whitelist_ips or ["127.0.0.1", "::1"])
        
        self.minute_requests: Dict[str, List[float]] = defaultdict(list)
        self.hour_requests: Dict[str, List[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        
        # Skip for whitelisted IPs
        if client_ip in self.whitelist_ips:
            return await call_next(request)
        
        # Skip for static/health paths
        skip_paths = ("/static", "/media", "/health", "/ready", "/docs", "/openapi.json")
        if request.url.path.startswith(skip_paths):
            return await call_next(request)
        
        now = time.time()
        minute_ago = now - 60
        hour_ago = now - 3600
        
        # Clean old entries
        self.minute_requests[client_ip] = [t for t in self.minute_requests[client_ip] if t > minute_ago]
        self.hour_requests[client_ip] = [t for t in self.hour_requests[client_ip] if t > hour_ago]
        
        # Check limits
        if len(self.minute_requests[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded (minute) for IP {client_ip}")
            return Response(
                content=json.dumps({
                    "error": "Too many requests",
                    "detail": f"Rate limit: {self.requests_per_minute} requests per minute",
                    "retry_after": 60
                }),
                status_code=429,
                media_type="application/json"
            )
        
        if len(self.hour_requests[client_ip]) >= self.requests_per_hour:
            logger.warning(f"Rate limit exceeded (hour) for IP {client_ip}")
            return Response(
                content=json.dumps({
                    "error": "Too many requests",
                    "detail": f"Rate limit: {self.requests_per_hour} requests per hour",
                    "retry_after": 3600
                }),
                status_code=429,
                media_type="application/json"
            )
        
        # Record request
        self.minute_requests[client_ip].append(now)
        self.hour_requests[client_ip].append(now)
        
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit-Minute"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining-Minute"] = str(
            self.requests_per_minute - len(self.minute_requests[client_ip])
        )
        
        return response


# ================= CORRELATION ID MIDDLEWARE =================
class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Add correlation ID for request tracing."""
    
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get(
            "X-Correlation-ID", 
            str(uuid4())
        )
        request.state.correlation_id = correlation_id

        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id

        return response


# ================= SECURITY HEADERS MIDDLEWARE =================
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Basic security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # HSTS for production
        if not getattr(settings, "DEBUG", True):
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        
        return response


# ================= REQUEST VALIDATION MIDDLEWARE =================
class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Validate incoming requests for common issues."""
    
    async def dispatch(self, request: Request, call_next):
        # Check for suspicious patterns in path
        suspicious_patterns = [
            r"\.\./",  # Path traversal
            r"\\",      # Backslash
            r"%00",     # Null byte
            r"%2e%2e",  # URL encoded path traversal
        ]
        
        path = request.url.path
        for pattern in suspicious_patterns:
            if re.search(pattern, path, re.IGNORECASE):
                logger.warning(f"Suspicious path detected: {path}")
                return Response(
                    content=json.dumps({"error": "Invalid request path"}),
                    status_code=400,
                    media_type="application/json"
                )
        
        return await call_next(request)


# ================= SETUP FUNCTION =================
def setup_middleware(app):
    """
    Setup all middleware in correct order.
    
    Order matters (added in reverse execution order):
    - Innermost: RequestValidation, Performance
    - Middle: Logging, SecurityHeaders, CorrelationId
    - Outermost: CORS, TrustedHosts
    """
    
    # Get settings with defaults
    debug = getattr(settings, "DEBUG", True)
    allowed_origins = getattr(settings, "ALLOWED_ORIGINS", ["*"])
    allowed_hosts = getattr(settings, "ALLOWED_HOSTS", ["*"])
    
    # CORS (outermost)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Execution-Time", "X-Correlation-ID"],
    )
    
    # Trusted hosts
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=allowed_hosts
    )
    
    # Correlation ID
    app.add_middleware(CorrelationIdMiddleware)
    
    # Security headers
    app.add_middleware(SecurityHeadersMiddleware)
    
    # Request validation
    app.add_middleware(RequestValidationMiddleware)
    
    # Performance tracking
    app.add_middleware(
        PerformanceMiddleware,
        slow_threshold_ms=getattr(settings, "SLOW_REQUEST_THRESHOLD_MS", 1000)
    )
    
    # Logging (innermost after processing)
    app.add_middleware(
        LoggingMiddleware,
        log_request_body=debug,
        log_response_body=debug,
    )
    
    # GZip compression
    app.add_middleware(GZipMiddleware, minimum_size=500)
    
    logger.info("✅ All middleware configured successfully")
    return app