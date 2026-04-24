# backend/app/core/middleware.py

from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from typing import Optional, Dict, Tuple
import logging
from collections import defaultdict
import time

from app.core.security import verify_access_token, verify_refresh_token

logger = logging.getLogger(__name__)


# ================= AUTH MIDDLEWARE =================
class AuthMiddleware(BaseHTTPMiddleware):
    """
    Lightweight Auth Middleware (NO RBAC)
    
    Features:
    - Extract access token from header or cookie
    - Extract refresh token from cookie (optional)
    - Validate token and attach user to request.state
    - No exception raising (fail silently)
    """
    
    # Skip auth for these paths
    SKIP_PATHS = {
        "/health",
        "/ready",
        "/",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/auth/login",
        "/auth/register",
        "/auth/refresh",
        "/auth/forgot-password",
        "/auth/reset-password",
    }

    async def dispatch(self, request: Request, call_next):
        # Skip auth for public paths
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)
        
        # Extract tokens
        access_token = self._extract_access_token(request)
        refresh_token = request.cookies.get("refresh_token")
        
        if access_token:
            payload = verify_access_token(access_token)
            
            if payload:
                # Attach user info to request state
                request.state.user_id = int(payload.get("sub")) if payload.get("sub") else None
                request.state.username = payload.get("username")
                request.state.user_role = payload.get("role")
                request.state.token_type = "access"
                request.state.is_authenticated = True
                
                logger.debug(
                    f"Auth attached: user_id={request.state.user_id}, "
                    f"role={request.state.user_role}"
                )
            else:
                # Token invalid but might be expired, check refresh token
                if refresh_token:
                    refresh_payload = verify_refresh_token(refresh_token)
                    if refresh_payload:
                        # Attach limited info (needs refresh)
                        request.state.user_id = int(refresh_payload.get("sub")) if refresh_payload.get("sub") else None
                        request.state.is_authenticated = False
                        request.state.needs_refresh = True
                        logger.debug(f"Access token expired, refresh available for user {request.state.user_id}")
        
        # Ensure default values for unauthenticated
        if not hasattr(request.state, 'is_authenticated'):
            request.state.is_authenticated = False
            request.state.user_id = None
            request.state.username = None
            request.state.user_role = None
        
        return await call_next(request)
    
    def _extract_access_token(self, request: Request) -> Optional[str]:
        """Extract access token from Authorization header or cookie."""
        # Try Authorization header first
        auth_header = request.headers.get("Authorization")
        
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                return parts[1]
        
        # Fallback to cookie
        return request.cookies.get("access_token")


# ================= RATE LIMIT MIDDLEWARE =================
class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limit using Redis with endpoint-specific limits.
    """
    
    # Path-specific rate limits (requests per minute)
    PATH_LIMITS = {
        "/auth/login": 10,
        "/auth/register": 5,
        "/auth/refresh": 20,
        "/submissions": 30,
        "/problems": 60,
        "/plagiarism/scan": 5,
        "/admin/backup": 3,
    }
    
    # Default limits
    DEFAULT_USER_LIMIT = 60
    DEFAULT_IP_LIMIT = 30
    WINDOW_SECONDS = 60

    def __init__(self, app):
        super().__init__(app)
        self._redis_client = None
    
    @property
    async def redis_client(self):
        """Lazy load Redis client."""
        if self._redis_client is None:
            from app.core.redis_client import redis_client
            await redis_client.connect()
            self._redis_client = redis_client
        return self._redis_client

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ready", "/"]:
            return await call_next(request)
        
        # Get rate limit for this path
        rate_limit = self._get_rate_limit(request)
        
        # Identify client
        user_id = getattr(request.state, "user_id", None)
        client_ip = request.client.host if request.client else "unknown"
        
        # Choose key and limit
        if user_id:
            key = f"ratelimit:user:{user_id}:{request.url.path}"
            limit = rate_limit.get("user", self.DEFAULT_USER_LIMIT)
        else:
            key = f"ratelimit:ip:{client_ip}:{request.url.path}"
            limit = rate_limit.get("ip", self.DEFAULT_IP_LIMIT)
        
        # Check rate limit
        is_limited, current, reset_time = await self._check_rate_limit(key, limit)
        
        if is_limited:
            logger.warning(
                f"Rate limit exceeded for {key}: {current}/{limit} "
                f"(path: {request.url.path})"
            )
            return Response(
                content=f'{{"detail": "Rate limit exceeded. Max {limit} requests per {self.WINDOW_SECONDS} seconds.", "retry_after": {reset_time}}}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json",
                headers={
                    "Retry-After": str(reset_time),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = max(0, limit - current - 1)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_time)
        
        return response
    
    def _get_rate_limit(self, request: Request) -> Dict[str, int]:
        """Get rate limits for specific path."""
        path = request.url.path
        
        # Check exact match
        if path in self.PATH_LIMITS:
            return {"user": self.PATH_LIMITS[path], "ip": self.PATH_LIMITS[path]}
        
        # Check prefix match
        for prefix, limit in self.PATH_LIMITS.items():
            if path.startswith(prefix):
                return {"user": limit, "ip": limit}
        
        # Default
        return {"user": self.DEFAULT_USER_LIMIT, "ip": self.DEFAULT_IP_LIMIT}
    
    async def _check_rate_limit(
        self, 
        key: str, 
        limit: int, 
        window: int = None
    ) -> Tuple[bool, int, int]:
        """
        Check if rate limit is exceeded.
        
        Returns:
            Tuple[is_limited, current_count, reset_time_seconds]
        """
        if window is None:
            window = self.WINDOW_SECONDS
        
        try:
            redis = await self.redis_client
            
            # Get current count using Redis atomic operations
            # Use INCR which returns new value
            new_count = await redis.incr(key)
            
            # If first request (count = 1), set expiration
            if new_count == 1:
                await redis.expire(key, window)
            
            # Get TTL for reset time
            ttl = await redis.ttl(key)
            reset_time = max(ttl, 0)
            
            # Check if limit exceeded
            if new_count > limit:
                return True, new_count, reset_time
            
            return False, new_count, reset_time
            
        except Exception as e:
            logger.error(f"Rate limit check error: {e}")
            # Fail open (allow request) when Redis is unavailable
            return False, 0, 0


# ================= IP WHITELIST MIDDLEWARE =================
class IPWhitelistMiddleware(BaseHTTPMiddleware):
    """
    Restrict access to certain paths by IP whitelist.
    Useful for admin endpoints.
    """
    
    # Paths that require whitelist
    PROTECTED_PATHS = {
        "/admin",
        "/metrics",
        "/debug",
        "/backups",
    }
    
    def __init__(self, app, whitelist_ips: list = None):
        super().__init__(app)
        self.whitelist_ips = set(whitelist_ips or ["127.0.0.1", "::1"])
    
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        
        # Check if path is protected
        is_protected = False
        for protected in self.PROTECTED_PATHS:
            if path.startswith(protected):
                is_protected = True
                break
        
        if is_protected:
            client_ip = request.client.host if request.client else "unknown"
            
            # Check IPv6 localhost as well
            if client_ip not in self.whitelist_ips and client_ip != "::1":
                logger.warning(f"Blocked access to {path} from IP {client_ip}")
                return Response(
                    content='{"detail": "Access denied from this IP"}',
                    status_code=status.HTTP_403_FORBIDDEN,
                    media_type="application/json"
                )
        
        return await call_next(request)


# ================= REQUEST SIZE LIMIT MIDDLEWARE =================
class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Limit request body size.
    """
    
    def __init__(self, app, max_size_mb: int = 10):
        super().__init__(app)
        self.max_size_bytes = max_size_mb * 1024 * 1024
    
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        
        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size_bytes:
                    logger.warning(
                        f"Request too large: {size} bytes > {self.max_size_bytes} bytes "
                        f"from {request.client.host if request.client else 'unknown'}"
                    )
                    return Response(
                        content=f'{{"detail": "Request too large. Max size: {self.max_size_bytes // (1024*1024)}MB"}}',
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        media_type="application/json"
                    )
            except ValueError:
                pass
        
        return await call_next(request)


# ================= REQUEST LOGGING MIDDLEWARE =================
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Log all requests with timing information.
    """
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000
        
        # Log request
        client_ip = request.client.host if request.client else "unknown"
        user_id = getattr(request.state, "user_id", None)
        
        logger.info(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Duration: {duration_ms:.2f}ms - "
            f"IP: {client_ip} - "
            f"User: {user_id or 'anonymous'}"
        )
        
        # Add timing header
        response.headers["X-Response-Time-MS"] = str(round(duration_ms, 2))
        
        return response


# ================= SETUP FUNCTION =================
def setup_middleware(app):
    """
    Setup all middleware in correct order.
    
    Order matters (executed in reverse order of addition):
    1. RequestLogging (outermost - first to receive request, last to send response)
    2. IP Whitelist (early reject)
    3. Request Size Limit
    4. Rate Limit
    5. Auth (innermost - last to process before route)
    """
    from app.config import settings
    
    # Request logging (outermost)
    app.add_middleware(RequestLoggingMiddleware)
    
    # IP Whitelist (for admin endpoints)
    if hasattr(settings, 'ADMIN_WHITELIST_IPS'):
        app.add_middleware(
            IPWhitelistMiddleware,
            whitelist_ips=settings.ADMIN_WHITELIST_IPS
        )
    
    # Request size limit
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_size_mb=getattr(settings, 'MAX_REQUEST_SIZE_MB', 10)
    )
    
    # Rate limit
    app.add_middleware(RateLimitMiddleware)
    
    # Auth (innermost)
    app.add_middleware(AuthMiddleware)
    
    logger.info("✅ Security middleware configured")
    return app