# backend/app/api/deps.py

from fastapi import Depends, HTTPException, status, Query, WebSocket, WebSocketException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError
from typing import Optional, Tuple, List, Dict, Any
from enum import Enum

from app.core.database import get_db
from app.core.security import (
    verify_token, 
    decode_token, 
    verify_access_token,
    verify_refresh_token,
    get_token_user_id
)
from app.models.user import User, UserRole
from app.config import settings

logger = logging.getLogger(__name__)


# ================= SECURITY SCHEME =================
security = HTTPBearer(
    auto_error=False,
    description="Enter JWT token: Bearer <token>",
    scheme_name="JWT Authentication"
)


# ================= USER DEPENDENCIES =================

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Get current user from token (optional, no authentication required).
    Returns None if no valid token provided.
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    payload = verify_token(token)
    
    if payload is None:
        return None
    
    user_id = payload.get("sub")
    if user_id is None:
        return None
    
    try:
        result = await db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        return user
    except Exception:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current user from JWT token (required authentication).
    Raises 401 if no valid token provided.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    try:
        payload = verify_access_token(token)
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload: missing user ID",
            )
        
        # Query user from database
        result = await db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled. Please contact administrator.",
            )
        
        return user
        
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token validation failed: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(e)}",
        )


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user (ensures account is active)."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    return current_user


async def get_current_user_with_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get current user with token metadata.
    Useful for debugging and audit logs.
    """
    user = await get_current_user(credentials, db)
    token = credentials.credentials
    
    return {
        "user": user,
        "token_preview": f"{token[:20]}...{token[-10:]}",
        "token_type": "access"
    }


# ================= ROLE-BASED DEPENDENCIES =================

async def get_current_student(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require student role."""
    if current_user.role not in [UserRole.STUDENT, UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied. Student role required."
        )
    return current_user


async def get_current_teacher(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require teacher or admin role."""
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied. Teacher or Admin role required."
        )
    return current_user


async def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Require admin role."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied. Admin role required."
        )
    return current_user


async def get_current_teacher_or_owner(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Require teacher/admin role OR be the problem owner.
    """
    from app.models.problem import Problem
    
    if current_user.role == UserRole.ADMIN:
        return current_user
    
    if current_user.role == UserRole.TEACHER:
        # Check if teacher owns the problem
        result = await db.execute(
            select(Problem).where(Problem.id == problem_id)
        )
        problem = result.scalar_one_or_none()
        
        if problem and problem.created_by == current_user.id:
            return current_user
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Permission denied. You must be the problem owner, teacher, or admin."
    )


def require_role(required_roles: List[UserRole]):
    """
    Factory function to create role checkers dynamically.
    
    Usage:
        @router.get("/admin-only", dependencies=[Depends(require_role([UserRole.ADMIN]))])
    """
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if current_user.role not in required_roles:
            role_names = [r.value for r in required_roles]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required roles: {', '.join(role_names)}"
            )
        return current_user
    return role_checker


# Predefined role checkers
require_student = require_role([UserRole.STUDENT])
require_teacher = require_role([UserRole.TEACHER, UserRole.ADMIN])
require_admin = require_role([UserRole.ADMIN])


# ================= PAGINATION DEPENDENCIES =================

async def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number (starts from 1)"),
    page_size: int = Query(20, ge=1, le=100, description="Number of items per page")
) -> Tuple[int, int]:
    """
    Get pagination parameters.
    
    Returns:
        Tuple of (offset, limit)
    """
    offset = (page - 1) * page_size
    return offset, page_size


async def get_pagination_dict(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page")
) -> Dict[str, int]:
    """
    Get pagination parameters as dictionary.
    
    Returns:
        Dict with offset, limit, page, page_size
    """
    return {
        "offset": (page - 1) * page_size,
        "limit": page_size,
        "page": page,
        "page_size": page_size
    }


# ================= FILTER DEPENDENCIES =================

class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


async def get_problem_filters(
    difficulty: Optional[str] = Query(None, description="Filter by difficulty (easy, medium, hard)"),
    search: Optional[str] = Query(None, description="Search by title or description"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    status: Optional[str] = Query(None, description="Filter by status (public, private)"),
    min_acceptance_rate: Optional[float] = Query(None, ge=0, le=100, description="Minimum acceptance rate"),
    sort_by: Optional[str] = Query("created_at", description="Sort field (created_at, title, acceptance_rate)"),
    sort_order: SortOrder = Query(SortOrder.DESC, description="Sort order (asc, desc)")
) -> Dict[str, Any]:
    """
    Get filters for problems listing.
    """
    filters = {}
    
    if difficulty:
        filters["difficulty"] = difficulty.lower()
    if search:
        filters["search"] = search
    if tag:
        filters["tag"] = tag
    if status:
        filters["status"] = status.lower()
    if min_acceptance_rate:
        filters["min_acceptance_rate"] = min_acceptance_rate
    
    filters["sort_by"] = sort_by
    filters["sort_order"] = sort_order.value
    
    return filters


async def get_submission_filters(
    problem_id: Optional[int] = Query(None, description="Filter by problem ID"),
    status: Optional[str] = Query(None, description="Filter by submission status"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum score"),
    max_score: Optional[float] = Query(None, ge=0, le=100, description="Maximum score"),
    from_date: Optional[str] = Query(None, description="Filter from date (ISO format)"),
    to_date: Optional[str] = Query(None, description="Filter to date (ISO format)"),
    plagiarism_flagged: Optional[bool] = Query(None, description="Filter flagged submissions")
) -> Dict[str, Any]:
    """
    Get filters for submissions listing.
    """
    filters = {}
    
    if problem_id:
        filters["problem_id"] = problem_id
    if status:
        filters["status"] = status.lower()
    if min_score is not None:
        filters["min_score"] = min_score
    if max_score is not None:
        filters["max_score"] = max_score
    if from_date:
        filters["from_date"] = from_date
    if to_date:
        filters["to_date"] = to_date
    if plagiarism_flagged is not None:
        filters["plagiarism_flagged"] = plagiarism_flagged
    
    return filters


# ================= WEBSOCKET AUTHENTICATION =================

async def get_current_user_ws(
    websocket: WebSocket,
    token: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Authenticate WebSocket connection using token from query parameter.
    
    Usage:
        @router.websocket("/ws")
        async def websocket_endpoint(
            websocket: WebSocket,
            user: User = Depends(get_current_user_ws)
        ):
            ...
    """
    # Try to get token from query parameter
    if not token:
        token = websocket.query_params.get("token")
    
    if not token:
        await websocket.close(code=1008, reason="Missing authentication token")
        return None
    
    try:
        payload = verify_access_token(token)
        if payload is None:
            await websocket.close(code=1008, reason="Invalid or expired token")
            return None
        
        user_id = payload.get("sub")
        if user_id is None:
            await websocket.close(code=1008, reason="Invalid token payload")
            return None
        
        result = await db.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        
        if user is None or not user.is_active:
            await websocket.close(code=1008, reason="User not found or inactive")
            return None
        
        return user
        
    except JWTError:
        await websocket.close(code=1008, reason="Invalid token")
        return None
    except Exception:
        await websocket.close(code=1011, reason="Internal error")
        return None


# ================= RATE LIMITING DEPENDENCY =================

async def check_rate_limit(
    request: Request,
    limit: int = 60,
    window: int = 60
) -> bool:
    """
    Check rate limit for current user/IP.
    Returns True if allowed, raises 429 if exceeded.
    """
    from app.core.redis_client import redis_client
    
    # Get client identifier
    user_id = getattr(request.state, "user_id", None)
    client_ip = request.client.host if request.client else "unknown"
    
    key = f"ratelimit:user:{user_id}" if user_id else f"ratelimit:ip:{client_ip}"
    action = request.url.path
    
    is_limited = await redis_client.is_rate_limited(
        key, action, limit=limit, window=window
    )
    
    if is_limited:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Max {limit} requests per {window} seconds."
        )
    
    return True


# ================= LOGGING =================
import logging

logger = logging.getLogger(__name__)


# ================= EXPORTS =================

__all__ = [
    # User dependencies
    "get_current_user",
    "get_current_user_optional",
    "get_current_active_user",
    "get_current_user_with_token",
    "get_current_user_ws",
    
    # Role dependencies
    "get_current_student",
    "get_current_teacher",
    "get_current_admin",
    "get_current_teacher_or_owner",
    "require_role",
    "require_student",
    "require_teacher",
    "require_admin",
    
    # Pagination
    "get_pagination_params",
    "get_pagination_dict",
    
    # Filters
    "get_problem_filters",
    "get_submission_filters",
    "SortOrder",
    
    # Rate limiting
    "check_rate_limit",
]


print("=" * 60)
print("✅ DEPENDENCIES LOADED SUCCESSFULLY")
print("   Available dependencies:")
print("     - get_current_user (required)")
print("     - get_current_user_optional (optional)")
print("     - get_current_user_ws (WebSocket)")
print("     - get_current_teacher, get_current_admin")
print("     - require_student, require_teacher, require_admin")
print("=" * 60)