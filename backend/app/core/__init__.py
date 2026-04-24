# backend/app/core/__init__.py

"""
Core package exports.
"""

# ================= DATABASE =================
from app.core.database import (
    Base,
    AsyncSessionLocal,
    get_db,
    get_db_context,
    init_db,
    close_db,
    check_database_health,
)

# ================= SECURITY =================
from app.core.security import (
    # Password
    get_password_hash,
    verify_password,
    is_password_weak,
    
    # Token creation
    create_access_token,
    create_refresh_token,
    create_reset_token,
    create_email_verification_token,
    create_session_token,
    
    # Token verification
    verify_token,
    verify_access_token,
    verify_refresh_token,
    verify_reset_token,
    verify_email_token,
    verify_session_token,
    
    # Token helpers
    get_token_user_id,
    get_token_expiry,
    is_token_expired,
    get_token_remaining_seconds,
    
    # Token blacklist
    blacklist_token,
    is_token_blacklisted,
    
    # Token refresh
    refresh_access_token,
    
    # Utilities
    generate_api_key,
    verify_api_key,
    generate_csrf_token,
    decode_token,
)

# ================= DEPENDENCIES =================
from app.api.deps import (
    get_current_user,
    get_current_user_optional,
    get_current_user_ws,
    get_current_teacher,
    get_current_admin,
    get_current_active_student,
    require_role,
    require_student,
    require_teacher,
    require_teacher_or_admin,
    require_admin,
    get_pagination,
)

# ================= CONFIG =================
from app.config import settings

# ================= LOGGING =================
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


# ================= EXPORTS =================
__all__ = [
    # Database
    "Base",
    "AsyncSessionLocal",
    "get_db",
    "get_db_context",
    "init_db",
    "close_db",
    "check_database_health",
    
    # Security - Password
    "get_password_hash",
    "verify_password",
    "is_password_weak",
    
    # Security - Token creation
    "create_access_token",
    "create_refresh_token",
    "create_reset_token",
    "create_email_verification_token",
    "create_session_token",
    
    # Security - Token verification
    "verify_token",
    "verify_access_token",
    "verify_refresh_token",
    "verify_reset_token",
    "verify_email_token",
    "verify_session_token",
    
    # Security - Token helpers
    "get_token_user_id",
    "get_token_expiry",
    "is_token_expired",
    "get_token_remaining_seconds",
    
    # Security - Blacklist
    "blacklist_token",
    "is_token_blacklisted",
    
    # Security - Refresh & Utils
    "refresh_access_token",
    "generate_api_key",
    "verify_api_key",
    "generate_csrf_token",
    "decode_token",
    
    # Dependencies
    "get_current_user",
    "get_current_user_optional",
    "get_current_user_ws",
    "get_current_teacher",
    "get_current_admin",
    "get_current_active_student",
    "require_role",
    "require_student",
    "require_teacher",
    "require_teacher_or_admin",
    "require_admin",
    "get_pagination",
    
    # Config
    "settings",
]


# ================= LAZY IMPORTS =================
def get_redis_client():
    """Lazy import Redis client."""
    from app.core.redis_client import redis_client
    return redis_client


def get_celery_app():
    """Lazy import Celery app."""
    from app.core.celery_app import celery_app
    return celery_app


def get_plagiarism_detector(threshold: float = 0.7):
    """Lazy import plagiarism detector."""
    from app.services.plagiarism.ast_detector import ASTPlagiarismDetector
    return ASTPlagiarismDetector(threshold=threshold)


def get_rate_limiter():
    """Lazy import rate limiter decorator."""
    from app.core.rate_limiter import rate_limit
    return rate_limit


def get_websocket_manager():
    """Lazy import WebSocket manager."""
    from app.core.websocket_manager import ws_manager
    return ws_manager


# ================= APP INFO =================
def get_version() -> str:
    """Get application version."""
    return getattr(settings, "APP_VERSION", "1.0.0")


def get_app_info() -> dict:
    """Get application information."""
    return {
        "name": "Online Judge Python",
        "version": get_version(),
        "description": "Hệ thống chấm bài lập trình Python tự động",
        "features": [
            "Auto grading with Docker sandbox",
            "AST-based plagiarism detection",
            "Real-time submission queue",
            "Teacher dashboard",
            "Admin panel"
        ]
    }


print("=" * 60)
print("✅ CORE PACKAGE LOADED SUCCESSFULLY")
print(f"   Version: {get_version()}")
print(f"   Database: {settings.DATABASE_URL.split('://')[0] if hasattr(settings, 'DATABASE_URL') else 'unknown'}")
print("=" * 60)