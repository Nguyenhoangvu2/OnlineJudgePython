"""
Simple rate limiter for FastAPI endpoints.
Supports in-memory storage (development) and can be extended for Redis (production).
"""

from functools import wraps
from fastapi import HTTPException, Request
from typing import Callable, Optional, Dict, List, Tuple
import time
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

# Simple in-memory rate limiter (use Redis in production)
_rate_limit_storage: Dict[str, List[float]] = defaultdict(list)


def rate_limit(limit: int = 10, window: int = 60, key_prefix: Optional[str] = None):
    """
    Rate limiting decorator.
    
    Args:
        limit: Number of requests allowed per window
        window: Time window in seconds
        key_prefix: Optional prefix for rate limit key (e.g., endpoint name)
    
    Example:
        @rate_limit(limit=5, window=60)
        @router.post("/login")
        async def login(request: Request):
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from kwargs or args
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            if not request:
                request = kwargs.get('request')
            
            if request:
                client_ip = request.client.host if request.client else "unknown"
                endpoint = key_prefix or func.__name__
                key = f"rate_limit:{endpoint}:{client_ip}"
                now = time.time()
                
                # Clean old entries
                _rate_limit_storage[key] = [
                    ts for ts in _rate_limit_storage[key] 
                    if now - ts < window
                ]
                
                # Check limit
                current_count = len(_rate_limit_storage[key])
                if current_count >= limit:
                    logger.warning(
                        f"Rate limit exceeded for {endpoint} from {client_ip}: "
                        f"{current_count}/{limit} requests in {window}s"
                    )
                    raise HTTPException(
                        status_code=429,
                        detail=f"Rate limit exceeded. Max {limit} requests per {window} seconds.",
                        headers={
                            "X-RateLimit-Limit": str(limit),
                            "X-RateLimit-Remaining": "0",
                            "X-RateLimit-Reset": str(int(now + window))
                        }
                    )
                
                # Add current request
                _rate_limit_storage[key].append(now)
                
                # Add rate limit headers to response (will be added by FastAPI)
                # Note: Headers are added after response is generated
                logger.debug(
                    f"Rate limit for {endpoint} from {client_ip}: "
                    f"{current_count + 1}/{limit} requests"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# ================= UTILITY FUNCTIONS =================

def get_rate_limit_status(key: str) -> Dict[str, any]:
    """
    Get current rate limit status for a specific key.
    
    Args:
        key: Rate limit key (e.g., "rate_limit:login:127.0.0.1")
    
    Returns:
        Dict with current count, limit, remaining, reset time
    """
    now = time.time()
    window = 60  # Default window, should match the decorator
    
    # Clean old entries first
    _rate_limit_storage[key] = [
        ts for ts in _rate_limit_storage[key] 
        if now - ts < window
    ]
    
    current_count = len(_rate_limit_storage[key])
    oldest_ts = min(_rate_limit_storage[key]) if _rate_limit_storage[key] else now
    reset_time = oldest_ts + window if _rate_limit_storage[key] else now
    
    return {
        "key": key,
        "current_count": current_count,
        "reset_time": reset_time,
        "seconds_until_reset": max(0, reset_time - now)
    }


def reset_rate_limit(key: Optional[str] = None) -> int:
    """
    Reset rate limit for a specific key or all keys.
    
    Args:
        key: Specific key to reset, or None to reset all
    
    Returns:
        Number of entries cleared
    """
    if key:
        if key in _rate_limit_storage:
            count = len(_rate_limit_storage[key])
            del _rate_limit_storage[key]
            logger.info(f"Reset rate limit for key: {key} ({count} entries)")
            return count
        return 0
    else:
        count = sum(len(v) for v in _rate_limit_storage.values())
        _rate_limit_storage.clear()
        logger.info(f"Reset all rate limits ({count} entries)")
        return count


def get_rate_limit_stats() -> Dict[str, any]:
    """
    Get statistics about current rate limit storage.
    """
    total_entries = sum(len(v) for v in _rate_limit_storage.values())
    total_keys = len(_rate_limit_storage)
    
    # Get top keys by entry count
    top_keys = sorted(
        _rate_limit_storage.items(),
        key=lambda x: len(x[1]),
        reverse=True
    )[:10]
    
    return {
        "total_keys": total_keys,
        "total_entries": total_entries,
        "top_keys": [
            {"key": k, "entries": len(v)} 
            for k, v in top_keys
        ]
    }


def cleanup_expired_entries() -> int:
    """
    Manually cleanup all expired rate limit entries.
    Returns number of entries removed.
    """
    now = time.time()
    total_removed = 0
    
    for key in list(_rate_limit_storage.keys()):
        original_count = len(_rate_limit_storage[key])
        _rate_limit_storage[key] = [
            ts for ts in _rate_limit_storage[key] 
            if now - ts < 60  # Default 60 second window
        ]
        removed = original_count - len(_rate_limit_storage[key])
        total_removed += removed
        
        if len(_rate_limit_storage[key]) == 0:
            del _rate_limit_storage[key]
    
    if total_removed > 0:
        logger.debug(f"Cleaned up {total_removed} expired rate limit entries")
    
    return total_removed


# ================= CLASS-BASED RATE LIMITER (FOR MORE CONTROL) =================

class RateLimiter:
    """
    Class-based rate limiter for more complex scenarios.
    Can be extended to use Redis for production.
    """
    
    def __init__(self, limit: int = 10, window: int = 60):
        self.limit = limit
        self.window = window
        self._storage: Dict[str, List[float]] = defaultdict(list)
    
    def _get_key(self, request: Request, suffix: str = "") -> str:
        """Generate rate limit key from request."""
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        return f"{path}:{client_ip}:{suffix}"
    
    def _cleanup(self, key: str):
        """Remove expired entries for a key."""
        now = time.time()
        self._storage[key] = [
            ts for ts in self._storage[key] 
            if now - ts < self.window
        ]
    
    def check(self, request: Request, suffix: str = "") -> Tuple[bool, Dict[str, any]]:
        """
        Check if request is within rate limit.
        
        Returns:
            Tuple of (allowed, info_dict)
        """
        key = self._get_key(request, suffix)
        self._cleanup(key)
        
        current_count = len(self._storage[key])
        allowed = current_count < self.limit
        
        info = {
            "allowed": allowed,
            "current": current_count,
            "limit": self.limit,
            "remaining": max(0, self.limit - current_count - (1 if allowed else 0)),
            "window": self.window
        }
        
        if self._storage[key]:
            oldest = min(self._storage[key])
            info["reset_at"] = oldest + self.window
            info["reset_in"] = max(0, (oldest + self.window) - time.time())
        
        return allowed, info
    
    def record(self, request: Request, suffix: str = "") -> None:
        """Record a request for rate limiting."""
        key = self._get_key(request, suffix)
        self._storage[key].append(time.time())
    
    async def __call__(self, request: Request, suffix: str = "") -> None:
        """Callable interface for use as dependency."""
        allowed, info = self.check(request, suffix)
        
        if not allowed:
            logger.warning(f"Rate limit exceeded for {request.client.host} on {request.url.path}")
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Max {self.limit} requests per {self.window} seconds.",
                headers={
                    "X-RateLimit-Limit": str(self.limit),
                    "X-RateLimit-Remaining": str(info["remaining"]),
                    "X-RateLimit-Reset": str(int(info.get("reset_at", time.time() + self.window)))
                }
            )
        
        self.record(request, suffix)


# ================= PREDEFINED RATE LIMITERS =================

# Common rate limit configurations
login_limiter = rate_limit(limit=5, window=300, key_prefix="login")      # 5 attempts per 5 minutes
register_limiter = rate_limit(limit=3, window=3600, key_prefix="register") # 3 attempts per hour
api_limiter = rate_limit(limit=100, window=60, key_prefix="api")          # 100 requests per minute
submission_limiter = rate_limit(limit=10, window=60, key_prefix="submit")  # 10 submissions per minute


# ================= EXPORTS =================
__all__ = [
    "rate_limit",
    "get_rate_limit_status",
    "reset_rate_limit",
    "get_rate_limit_stats",
    "cleanup_expired_entries",
    "RateLimiter",
    "login_limiter",
    "register_limiter",
    "api_limiter",
    "submission_limiter",
]


print("=" * 60)
print("✅ RATE LIMITER MODULE LOADED SUCCESSFULLY")
print(f"   Type: In-memory (development)")
print(f"   Total keys in storage: {len(_rate_limit_storage)}")
print("=" * 60)