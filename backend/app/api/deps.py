# backend/app/api/deps.py

from typing import Optional, List, Dict, Any
from fastapi import Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import logging

from app.core.database import get_db, AsyncSessionLocal
from app.core.security import verify_token, decode_token
from app.models.user import User, UserRole

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=True)


# ================= TOKEN UTILS =================
def get_user_id_from_token(token: str) -> Optional[int]:
    """Extract user ID from token."""
    payload = verify_token(token)
    if payload is None:
        return None
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


def get_token_expiry(token: str) -> Optional[datetime]:
    """Get token expiration time."""
    payload = decode_token(token)
    if payload is None:
        return None
    exp = payload.get("exp")
    if exp:
        return datetime.fromtimestamp(exp)
    return None


# ================= SIMPLE USER CACHE =================
_user_cache: Dict[int, datetime] = {}
CACHE_TTL_SECONDS = 60


def _clean_expired_cache():
    """Clean expired cache entries."""
    now = datetime.utcnow()
    expired = [uid for uid, cached_at in _user_cache.items() 
               if now - cached_at > timedelta(seconds=CACHE_TTL_SECONDS)]
    for uid in expired:
        del _user_cache[uid]
        logger.debug(f"Cleaned expired cache for user {uid}")


def is_user_cached(user_id: int) -> bool:
    """Check if user is in cache (not expired)."""
    _clean_expired_cache()
    return user_id in _user_cache


def mark_user_cached(user_id: int):
    """Mark user as cached."""
    _user_cache[user_id] = datetime.utcnow()


def invalidate_user_cache(user_id: int):
    """Invalidate cached user data."""
    if user_id in _user_cache:
        del _user_cache[user_id]
        logger.debug(f"User cache invalidated for user {user_id}")


# ================= OPTIONAL USER =================
async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user if authenticated, otherwise return None."""
    if not credentials:
        return None

    user_id = get_user_id_from_token(credentials.credentials)
    if not user_id:
        return None

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    return user


# ================= REQUIRED USER =================
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current user, raise 401 if not authenticated."""
    token = credentials.credentials
    
    expiry = get_token_expiry(token)
    if expiry and expiry < datetime.utcnow():
        logger.warning("Expired token used")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = get_user_id_from_token(token)
    if not user_id:
        logger.warning("Invalid token used - cannot extract user ID")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        logger.warning(f"User {user_id} not found in database")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user.is_active:
        logger.warning(f"User {user.username} is disabled")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    mark_user_cached(user_id)
    return user


# ================= WEBSOCKET AUTHENTICATION (NEW) =================
async def get_current_user_ws(
    websocket: WebSocket,
    token: Optional[str] = None,
) -> User:
    """
    Get current user for WebSocket connections.
    Token is passed as query parameter: ws://localhost:8000/ws?token=xxx
    """
    # Extract token from query parameters
    if not token:
        token = websocket.query_params.get("token")
    
    if not token:
        await websocket.close(code=4001, reason="Missing authentication token")
        raise HTTPException(status_code=401, detail="Missing token")
    
    user_id = get_user_id_from_token(token)
    if not user_id:
        await websocket.close(code=4002, reason="Invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user from database
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            await websocket.close(code=4003, reason="User not found")
            raise HTTPException(status_code=401, detail="User not found")
        
        if not user.is_active:
            await websocket.close(code=4004, reason="User account is disabled")
            raise HTTPException(status_code=403, detail="User account is disabled")
        
        return user


# ================= ROLE CHECKERS =================
async def get_current_teacher(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require teacher or admin role."""
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        logger.warning(f"User {current_user.username} (role={current_user.role.value}) attempted teacher-only action")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher or Admin role required"
        )
    return current_user


async def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require admin role."""
    if current_user.role != UserRole.ADMIN:
        logger.warning(f"User {current_user.username} (role={current_user.role.value}) attempted admin-only action")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required"
        )
    return current_user


async def get_current_active_student(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require student role."""
    if current_user.role != UserRole.STUDENT:
        logger.warning(f"User {current_user.username} (role={current_user.role.value}) attempted student-only action")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student role required"
        )
    return current_user


# ================= ROLE FACTORY =================
def require_role(required_roles: List[UserRole]):
    """Factory function to create role checkers dynamically."""
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if current_user.role == UserRole.ADMIN:
            return current_user
        
        if current_user.role not in required_roles:
            role_names = [r.value for r in required_roles]
            logger.warning(
                f"User {current_user.username} (role={current_user.role.value}) "
                f"attempted action requiring {role_names}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required roles: {', '.join(role_names)}"
            )
        return current_user
    return role_checker


# ================= PAGINATION =================
async def get_pagination(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page")
) -> Dict[str, Any]:
    """Get pagination parameters."""
    return {
        "offset": (page - 1) * page_size,
        "limit": page_size,
        "page": page,
        "page_size": page_size
    }


# ================= PREDEFINED ROLE CHECKERS =================
require_student = require_role([UserRole.STUDENT])
require_teacher = require_role([UserRole.TEACHER])
require_teacher_or_admin = require_role([UserRole.TEACHER, UserRole.ADMIN])
require_admin = require_role([UserRole.ADMIN])


# ================= CURRENT USER INFO WITH TOKEN DETAILS =================
async def get_current_user_with_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get current user with token metadata."""
    user = await get_current_user(credentials, db)
    token = credentials.credentials
    
    return {
        "user": user,
        "token_preview": f"{token[:20]}...{token[-10:]}",
        "token_expiry": get_token_expiry(token)
    }


# ================= HELPER FUNCTIONS =================
def user_has_role(user: User, roles: List[UserRole]) -> bool:
    """Check if user has any of the specified roles."""
    if user.role == UserRole.ADMIN:
        return True
    return user.role in roles


def get_user_permissions(user: User) -> List[str]:
    """Get list of permissions for a user based on role."""
    permissions = {
        UserRole.STUDENT: [
            "submit_code",
            "view_own_submissions",
            "view_public_problems",
            "change_own_password"
        ],
        UserRole.TEACHER: [
            "create_problem",
            "edit_own_problems",
            "view_all_submissions",
            "view_plagiarism_reports",
            "run_plagiarism_detection",
            "view_student_stats",
            "submit_code",
            "view_public_problems"
        ],
        UserRole.ADMIN: [
            "manage_users",
            "manage_all_problems",
            "view_all_submissions",
            "view_system_stats",
            "manage_plagiarism_settings",
            "batch_rejudge",
            "view_logs",
            "create_backup",
            "restore_backup",
            *permissions.get(UserRole.TEACHER, []),
            *permissions.get(UserRole.STUDENT, [])
        ]
    }
    
    if user.role == UserRole.ADMIN:
        return list(set(permissions[UserRole.ADMIN]))
    
    return permissions.get(user.role, [])


print("=" * 60)
print("✅ DEPENDENCIES LOADED SUCCESSFULLY")
print(f"   File: {__file__}")
print("   Available role checkers:")
print("     - get_current_user")
print("     - get_current_user_optional")
print("     - get_current_user_ws (WebSocket)")
print("     - get_current_teacher")
print("     - get_current_admin")
print("     - get_current_active_student")
print("     - require_role (factory)")
print("     - require_student, require_teacher, require_admin")
print("=" * 60)