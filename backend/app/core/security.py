# backend/app/core/security.py

from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Set
from jose import JWTError, jwt
from passlib.context import CryptContext
import secrets
import hmac
import hashlib
import logging          # ✅ THÊM DÒNG NÀY
from functools import lru_cache

# from app.config import settings  # TẠM COMMENT

logger = logging.getLogger(__name__)


# ================= TEMPORARY SETTINGS =================
class TempSettings:
    SECRET_KEY: str = "your-secret-key-change-in-production-123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

settings = TempSettings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory token blacklist (use Redis in production)
_token_blacklist: Set[str] = set()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ================= PASSWORD =================
def get_password_hash(password: str) -> str:
    """Hash password bằng bcrypt"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Xác thực password (timing-safe)"""
    if not hashed_password:
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # Prevent timing attacks
        return False


def is_password_weak(password: str) -> bool:
    """Check if password is weak/common"""
    common_passwords = {
        "password", "123456", "12345678", "qwerty", "abc123",
        "monkey", "letmein", "dragon", "baseball", "iloveyou"
    }
    return password.lower() in common_passwords


# ================= JWT CORE =================
def _create_token(
    data: Dict[str, Any],
    token_type: str,
    expires_delta: timedelta,
) -> str:
    now = utc_now()
    to_encode = data.copy()
    to_encode.update(
        {
            "exp": now + expires_delta,
            "iat": now,
            "nbf": now,
            "type": token_type,
            "jti": secrets.token_hex(16),
        }
    )
    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create access token (short-lived)"""
    return _create_token(
        data=data,
        token_type="access",
        expires_delta=expires_delta
        or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
    previous_token_id: Optional[str] = None
) -> str:
    """
    Create refresh token with rotation support.
    If previous_token_id is provided, it will be blacklisted.
    """
    if previous_token_id:
        blacklist_token(previous_token_id)
    
    return _create_token(
        data=data,
        token_type="refresh",
        expires_delta=expires_delta
        or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def create_reset_token(email: str) -> str:
    """Create password reset token (short-lived)"""
    return _create_token(
        data={"sub": email, "type": "reset"},
        token_type="reset",
        expires_delta=timedelta(hours=1),
    )


def create_email_verification_token(user_id: int) -> str:
    """Create email verification token"""
    return _create_token(
        data={"sub": str(user_id), "type": "email_verification"},
        token_type="email_verification",
        expires_delta=timedelta(days=7),
    )


def create_session_token(user_id: int) -> str:
    """Create a session token for WebSocket connections"""
    return _create_token(
        data={"sub": str(user_id), "type": "session"},
        token_type="session",
        expires_delta=timedelta(hours=24),
    )


# ================= TOKEN VERIFICATION =================
def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        
        # Check if token is blacklisted
        if is_token_blacklisted(payload.get("jti")):
            return None
            
        return payload
    except JWTError:
        return None


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify access token"""
    payload = verify_token(token)
    if payload is None or payload.get("type") != "access":
        return None
    return payload


def verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify refresh token"""
    payload = verify_token(token)
    if payload is None or payload.get("type") != "refresh":
        return None
    return payload


def verify_reset_token(token: str) -> Optional[str]:
    """Verify password reset token and return email"""
    payload = verify_token(token)
    if payload is None or payload.get("type") != "reset":
        return None
    return payload.get("sub")


def verify_email_token(token: str) -> Optional[int]:
    """Verify email verification token and return user_id"""
    payload = verify_token(token)
    if payload is None or payload.get("type") != "email_verification":
        return None
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


def verify_session_token(token: str) -> Optional[int]:
    """Verify session token and return user_id"""
    payload = verify_token(token)
    if payload is None or payload.get("type") != "session":
        return None
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


# ================= TOKEN BLACKLIST (for logout) =================
def blacklist_token(jti: str) -> None:
    """Add token to blacklist (for logout)"""
    if jti:
        _token_blacklist.add(jti)


def is_token_blacklisted(jti: str) -> bool:
    """Check if token is blacklisted"""
    return jti in _token_blacklist


def blacklist_user_tokens(user_id: int) -> None:
    """
    Blacklist all tokens for a user (force logout).
    In production, use Redis with user_id -> tokens mapping.
    """
    # This would require storing token-user mapping
    # Simplified version for now
    pass


# ================= TOKEN HELPERS =================
def get_token_user_id(token: str) -> Optional[int]:
    """Extract user ID from token without full verification"""
    payload = verify_token(token)
    if payload is None:
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    try:
        return int(user_id)
    except (ValueError, TypeError):
        return None


def get_token_expiry(token: str) -> Optional[datetime]:
    """Get token expiration time"""
    payload = verify_token(token)
    if payload is None:
        return None
    exp = payload.get("exp")
    if exp:
        return datetime.fromtimestamp(exp, tz=timezone.utc)
    return None


def is_token_expired(token: str) -> bool:
    """Check if token is expired"""
    expiry = get_token_expiry(token)
    if expiry is None:
        return True
    return expiry < utc_now()


def get_token_remaining_seconds(token: str) -> int:
    """Get remaining seconds until token expires"""
    expiry = get_token_expiry(token)
    if expiry is None:
        return 0
    remaining = (expiry - utc_now()).total_seconds()
    return max(0, int(remaining))


# ================= TOKEN REFRESH WITH ROTATION =================
def refresh_access_token(refresh_token: str) -> Optional[Dict[str, Any]]:
    """
    Refresh access token using refresh token (with rotation).
    Returns new access and refresh tokens.
    """
    payload = verify_refresh_token(refresh_token)
    if payload is None:
        return None
    
    user_id = payload.get("sub")
    if user_id is None:
        return None
    
    # Blacklist old refresh token
    blacklist_token(payload.get("jti"))
    
    # Create new tokens
    new_access = create_access_token(data={"sub": user_id})
    new_refresh = create_refresh_token(
        data={"sub": user_id},
        previous_token_id=payload.get("jti")
    )
    
    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


# ================= HASHING UTILITIES =================
def hash_api_key(api_key: str) -> str:
    """Hash API key for storage (using SHA-256)"""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(plain_key: str, hashed_key: str) -> bool:
    """Verify API key against hash (timing-safe)"""
    return hmac.compare_digest(hash_api_key(plain_key), hashed_key)


def generate_api_key() -> str:
    """Generate a secure API key"""
    return f"oj_{secrets.token_urlsafe(32)}"


# ================= CSRF TOKEN =================
def generate_csrf_token() -> str:
    """Generate CSRF token for forms"""
    return secrets.token_urlsafe(32)


# ================= DECODE TOKEN (DEBUGGING) =================
def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode JWT token without signature verification (for debugging only).
    
    Args:
        token: JWT token string
    
    Returns:
        Decoded payload if valid, None otherwise
    """
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_signature": False}
        )
    except JWTError:
        return None


# ================= EXPORTS =================
__all__ = [
    # Password
    "get_password_hash",
    "verify_password",
    "is_password_weak",
    
    # Token creation
    "create_access_token",
    "create_refresh_token",
    "create_reset_token",
    "create_email_verification_token",
    "create_session_token",
    
    # Token verification
    "verify_token",
    "verify_access_token",
    "verify_refresh_token",
    "verify_reset_token",
    "verify_email_token",
    "verify_session_token",
    
    # Token helpers
    "get_token_user_id",
    "get_token_expiry",
    "is_token_expired",
    "get_token_remaining_seconds",
    
    # Token blacklist
    "blacklist_token",
    "is_token_blacklisted",
    "blacklist_user_tokens",
    
    # Token refresh
    "refresh_access_token",
    
    # API Keys
    "hash_api_key",
    "verify_api_key",
    "generate_api_key",
    
    # CSRF
    "generate_csrf_token",
    
    # Utilities
    "utc_now",
    "decode_token",
]


print("=" * 60)
print("✅ SECURITY MODULE LOADED SUCCESSFULLY")
print(f"   Algorithm: {settings.ALGORITHM}")
print(f"   Access token expiry: {settings.ACCESS_TOKEN_EXPIRE_MINUTES} minutes")
print(f"   Refresh token expiry: {settings.REFRESH_TOKEN_EXPIRE_DAYS} days")
print("=" * 60)