# backend/app/middleware/__init__.py

"""
Middleware exports.
"""

from app.core.middleware import (
    AuthMiddleware,
    IPRateLimitMiddleware,
    IPWhitelistMiddleware,
    RequestSizeLimitMiddleware,
    LoggingMiddleware,
    PerformanceMiddleware,
    CorrelationIdMiddleware,
    SecurityHeadersMiddleware,
    RequestValidationMiddleware,
    setup_middleware,
)

# Aliases
RateLimitMiddleware = IPRateLimitMiddleware
RequestLoggingMiddleware = LoggingMiddleware

# Compression
from fastapi.middleware.gzip import GZipMiddleware as CompressionMiddleware


def setup_all_middleware(app):
    """Setup all middleware."""
    app = setup_middleware(app)
    return app


__all__ = [
    "AuthMiddleware",
    "IPRateLimitMiddleware",
    "RateLimitMiddleware",
    "IPWhitelistMiddleware",
    "RequestSizeLimitMiddleware",
    "LoggingMiddleware",
    "RequestLoggingMiddleware",
    "PerformanceMiddleware",
    "CorrelationIdMiddleware",
    "SecurityHeadersMiddleware",
    "RequestValidationMiddleware",
    "CompressionMiddleware",
    "setup_middleware",
    "setup_all_middleware",
]

print("=" * 60)
print("✅ MIDDLEWARE PACKAGE LOADED SUCCESSFULLY")
print("=" * 60)