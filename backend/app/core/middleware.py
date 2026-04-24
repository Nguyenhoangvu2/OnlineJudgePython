# backend/app/core/middleware.py

"""
Core middleware for FastAPI application.
"""

from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional, Dict, Any, List, Tuple
import time
import logging
from collections import defaultdict
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ================= AUTH MIDDLEWARE =================

class AuthMiddleware(BaseHTTPMiddleware):
    """
    Auth Middleware - extracts JWT token and attaches user info to request.state.
    """
    
    # Skip auth for these paths
    SKIP_PATHS = {
        "/health", "/ready", "/", "/docs", "/openapi.json", "/redoc",
        "/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/refresh",
        "/api/v1/auth/forgot-password", "/api/v1/auth/reset-password"
    }

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public paths
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)
        
        # Extract token from header
        auth_header = request.headers.get("Authorization")
        token = None
        
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
        
        # Also check cookie
        if not token:
            token = request.cookies.get("access_token")
        
        if token:
            # Verify token and attach user info
            from app.core.security import verify_access_token
            payload = verify_access_token(token)
            
            if payload:
                request.state.user_id = int(payload.get("sub")) if payload.get("sub") else None
                request.state.username = payload.get("username")
                request.state.user_role = payload.get("role")
                request.state.is_authenticated = True
        
        # Default values for unauthenticated
        if not hasattr(request.state, 'is_authenticated'):
            request.state.is_authenticated = False
            request.state.user_id = None
            request.state.username = None
            request.state.user_role = None
        
        return await call_next(request)


# ================= RATE LIMIT MIDDLEWARE =================

class IPRateLimitMiddleware(BaseHTTPMiddleware):
    """
    IP-based rate limiting middleware (in-memory).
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
            return Response(
                content='{"detail": "Too many requests. Rate limit exceeded per minute."}',
                status_code=429,
                media_type="application/json"
            )
        
        if len(self.hour_requests[client_ip]) >= self.requests_per_hour:
            return Response(
                content='{"detail": "Too many requests. Rate limit exceeded per hour."}',
                status_code=429,
                media_type="application/json"
            )
        
        # Record request
        self.minute_requests[client_ip].append(now)
        self.hour_requests[client_ip].append(now)
        
        return await call_next(request)


# ================= IP WHITELIST MIDDLEWARE =================

class IPWhitelistMiddleware(BaseHTTPMiddleware):
    """Restrict access to certain paths by IP whitelist."""
    
    PROTECTED_PATHS = {"/admin", "/metrics", "/debug"}
    
    def __init__(self, app, whitelist_ips: list = None):
        super().__init__(app)
        self.whitelist_ips = set(whitelist_ips or ["127.0.0.1", "::1"])
    
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        
        is_protected = any(path.startswith(p) for p in self.PROTECTED_PATHS)
        
        if is_protected:
            client_ip = request.client.host if request.client else "unknown"
            
            if client_ip not in self.whitelist_ips:
                return Response(
                    content='{"detail": "Access denied from this IP"}',
                    status_code=403,
                    media_type="application/json"
                )
        
        return await call_next(request)


# ================= REQUEST SIZE LIMIT MIDDLEWARE =================

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Limit request body size."""
    
    def __init__(self, app, max_size_mb: int = 10):
        super().__init__(app)
        self.max_size_bytes = max_size_mb * 1024 * 1024
    
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        
        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size_bytes:
                    return Response(
                        content=f'{{"detail": "Request too large. Max size: {self.max_size_bytes // (1024*1024)}MB"}}',
                        status_code=413,
                        media_type="application/json"
                    )
            except ValueError:
                pass
        
        return await call_next(request)


# ================= LOGGING MIDDLEWARE =================

class LoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests with timing information."""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        response = await call_next(request)
        
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
        
        logger.info(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {process_time:.2f}ms"
        )
        
        return response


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
            logger.warning(f"⚠️ Slow request: {request.method} {request.url.path} took {duration:.2f}ms")
        
        response.headers["X-Execution-Time"] = f"{duration:.2f}ms"
        return response


# ================= CORRELATION ID MIDDLEWARE =================

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Add correlation ID for request tracing."""
    
    async def dispatch(self, request: Request, call_next):
        from uuid import uuid4
        
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid4()))
        request.state.correlation_id = correlation_id
        
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        
        return response


# ================= SECURITY HEADERS MIDDLEWARE =================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        return response


# ================= REQUEST VALIDATION MIDDLEWARE =================

class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Validate incoming requests for common issues."""
    
    async def dispatch(self, request: Request, call_next):
        import re
        
        suspicious_patterns = [
            r"\.\./", r"\\", r"%00", r"%2e%2e"
        ]
        
        path = request.url.path
        for pattern in suspicious_patterns:
            if re.search(pattern, path, re.IGNORECASE):
                return Response(
                    content='{"detail": "Invalid request path"}',
                    status_code=400,
                    media_type="application/json"
                )
        
        return await call_next(request)


# ================= SETUP FUNCTION =================

def setup_middleware(app):
    """Setup all middleware in correct order."""
    
    # Order matters (added in reverse execution order)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(PerformanceMiddleware)
    app.add_middleware(RequestValidationMiddleware)
    
    logger.info("✅ Middleware configured successfully")
    return app


print("=" * 60)
print("✅ CORE MIDDLEWARE LOADED SUCCESSFULLY")
print("   Available middleware: AuthMiddleware, LoggingMiddleware, SecurityHeadersMiddleware, etc.")
print("=" * 60)