# backend/app/api/v1/auth.py

from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from datetime import datetime, timedelta
import re
import logging
from typing import Optional

from app.core.database import get_db
from app.core.security import (
    get_password_hash, verify_password, create_access_token, 
    create_refresh_token, verify_token
)
# from app.core.rate_limiter import rate_limit  # TẠM THỜI COMMENT - sẽ tạo sau
from app.models.user import User, UserRole
from app.schemas.auth import (
    UserCreate, UserLogin, UserResponse, Token, 
    ChangePasswordRequest, MessageResponse, RefreshTokenRequest,
    ForgotPasswordRequest, ResetPasswordRequest, EmailVerificationRequest
)
from app.api.deps import get_current_user, get_current_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ================= UTILS =================
def validate_password(password: str) -> None:
    """Validate password strength."""
    errors = []
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter")
    if not re.search(r"[0-9]", password):
        errors.append("Password must contain at least one number")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        errors.append("Password must contain at least one special character")
    
    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Password validation failed", "errors": errors}
        )


def validate_username(username: str) -> None:
    """Validate username format."""
    if not re.match(r"^[a-zA-Z0-9_]{3,20}$", username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must be 3-20 characters and contain only letters, numbers, and underscore"
        )


def validate_email(email: str) -> None:
    """Validate email format."""
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format"
        )


# ================= REGISTER =================
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
# @rate_limit(limit=5, window=3600)  # TẠM COMMENT
async def register(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user account.
    - Students can register directly
    - Teacher registration requires admin approval
    """
    client_ip = request.client.host
    logger.info(f"Registration attempt from IP {client_ip} for username: {user_data.username}")
    
    # Validate inputs
    validate_username(user_data.username)
    validate_email(user_data.email)
    validate_password(user_data.password)
    
    # Check existing user
    result = await db.execute(select(User).where(User.username == user_data.username.lower()))
    if result.scalar_one_or_none():
        logger.warning(f"Registration failed: Username {user_data.username} already exists")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        logger.warning(f"Registration failed: Email {user_data.email} already exists")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists"
        )
    
    # Determine role
    role_mapping = {
        "student": UserRole.STUDENT,
        "teacher": UserRole.TEACHER,
    }
    requested_role = user_data.role.lower() if user_data.role else "student"
    role = role_mapping.get(requested_role, UserRole.STUDENT)
    
    # Teachers need admin approval
    if role == UserRole.TEACHER:
        is_verified = False
        is_active = False
        verification_message = "Registration submitted. Your account will be activated by an administrator."
    else:
        is_verified = True
        is_active = True
        verification_message = None
    
    # Create user
    new_user = User(
        username=user_data.username.lower(),
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name,
        role=role,
        is_active=is_active,
        is_verified=is_verified,
        created_at=datetime.utcnow(),
        created_ip=client_ip
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    logger.info(f"User registered successfully: {new_user.username} (ID: {new_user.id}, Role: {role.value})")
    
    # Convert to response
    response = UserResponse.model_validate(new_user)
    
    # Add message for teachers
    if verification_message:
        return {**response.model_dump(), "message": verification_message}
    
    return response


# ================= LOGIN =================
@router.post("/login", response_model=Token)
# @rate_limit(limit=10, window=300)  # TẠM COMMENT
async def login(
    login_data: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user and return access token.
    """
    client_ip = request.client.host
    logger.info(f"Login attempt from IP {client_ip} for username: {login_data.username}")
    
    # Find user by username or email
    result = await db.execute(
        select(User).where(
            or_(
                User.username == login_data.username.lower(),
                User.email == login_data.username
            )
        )
    )
    user = result.scalar_one_or_none()
    
    # Check credentials
    if not user or not verify_password(login_data.password, user.hashed_password):
        logger.warning(f"Failed login attempt for {login_data.username} from {client_ip}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Check account status
    if not user.is_active:
        logger.warning(f"Login attempt on disabled account: {user.username}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Please contact administrator."
        )
    
    if not user.is_verified and user.role == UserRole.TEACHER:
        logger.warning(f"Login attempt on unverified teacher account: {user.username}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account pending verification. Please wait for admin approval."
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    user.last_login_ip = client_ip
    user.login_count = (user.login_count or 0) + 1
    await db.commit()
    
    # Create tokens
    access_token = create_access_token(data={
        "sub": str(user.id),
        "username": user.username,
        "role": user.role.value,
        "email": user.email
    })
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    logger.info(f"User logged in successfully: {user.username} (ID: {user.id})")
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=1800,  # 30 minutes
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )


# ================= REFRESH TOKEN =================
@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    """
    logger.info("Token refresh request received")
    
    payload = verify_token(refresh_data.refresh_token)
    if payload is None:
        logger.warning("Invalid refresh token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        logger.warning(f"Refresh token failed: User {user_id} not found or inactive")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new tokens
    access_token = create_access_token(data={
        "sub": str(user.id),
        "username": user.username,
        "role": user.role.value,
        "email": user.email
    })
    new_refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    logger.info(f"Token refreshed for user: {user.username}")
    
    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=1800,
        token_type="bearer"
    )


# ================= CHANGE PASSWORD =================
@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change user's password (requires old password).
    """
    logger.info(f"Password change request for user: {current_user.username}")
    
    # Verify old password
    if not verify_password(request.old_password, current_user.hashed_password):
        logger.warning(f"Password change failed: Incorrect old password for {current_user.username}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    # Check new passwords match
    if request.new_password != request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New passwords do not match"
        )
    
    # Validate new password strength
    validate_password(request.new_password)
    
    # Update password
    current_user.hashed_password = get_password_hash(request.new_password)
    current_user.password_updated_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Password changed successfully for user: {current_user.username}")
    
    return MessageResponse(
        message="Password changed successfully",
        details={"user_id": current_user.id}
    )


# ================= FORGOT PASSWORD =================
@router.post("/forgot-password", response_model=MessageResponse)
# @rate_limit(limit=3, window=3600)  # TẠM COMMENT
async def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Request password reset (sends email with reset link).
    """
    logger.info(f"Password reset requested for email: {request.email}")
    
    result = await db.execute(
        select(User).where(User.email == request.email)
    )
    user = result.scalar_one_or_none()
    
    # Don't reveal if user exists for security
    if not user:
        logger.warning(f"Password reset requested for non-existent email: {request.email}")
        return MessageResponse(
            message="If an account exists with this email, you will receive a password reset link"
        )
    
    # Generate reset token
    reset_token = create_access_token(
        data={"sub": str(user.id), "type": "password_reset"},
        expires_delta=timedelta(minutes=30)
    )
    
    # Store reset token in database
    user.reset_token = reset_token
    user.reset_token_expires = datetime.utcnow() + timedelta(minutes=30)
    await db.commit()
    
    # TODO: Send reset email in background when email service is ready
    # background_tasks.add_task(send_password_reset_email, user.email, reset_token, user.username)
    
    logger.info(f"Password reset token generated for: {request.email}")
    
    return MessageResponse(
        message="If an account exists with this email, you will receive a password reset link"
    )


# ================= RESET PASSWORD =================
@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Reset password using token from email.
    """
    logger.info("Password reset attempt with token")
    
    # Verify token
    payload = verify_token(request.token)
    if not payload or payload.get("type") != "password_reset":
        logger.warning("Invalid or expired password reset token")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    
    if not user:
        logger.warning(f"Password reset failed: User {user_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check token validity in database
    if user.reset_token != request.token or user.reset_token_expires < datetime.utcnow():
        logger.warning(f"Password reset failed: Invalid or expired token for user {user.username}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    # Validate new password
    validate_password(request.new_password)
    
    # Update password
    user.hashed_password = get_password_hash(request.new_password)
    user.reset_token = None
    user.reset_token_expires = None
    user.password_updated_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Password reset successfully for user: {user.username}")
    
    return MessageResponse(message="Password reset successfully. You can now login with your new password.")


# ================= VERIFY EMAIL =================
@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    request: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user's email address using token.
    """
    logger.info("Email verification attempt")
    
    payload = verify_token(request.token)
    if not payload or payload.get("type") != "email_verification":
        logger.warning("Invalid email verification token")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    
    if not user:
        logger.warning(f"Email verification failed: User {user_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.is_verified:
        return MessageResponse(message="Email already verified")
    
    user.is_verified = True
    user.verified_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Email verified for user: {user.username}")
    
    return MessageResponse(message="Email verified successfully")


# ================= RESEND VERIFICATION EMAIL =================
@router.post("/resend-verification", response_model=MessageResponse)
# @rate_limit(limit=3, window=3600)  # TẠM COMMENT
async def resend_verification_email(
    email: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Resend email verification link.
    """
    logger.info(f"Resend verification requested for: {email}")
    
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    if not user or user.is_verified:
        return MessageResponse(
            message="If your email is not verified, you will receive a new verification link"
        )
    
    # TODO: Send verification email in background
    # background_tasks.add_task(send_verification_email, user.email, user.id)
    
    return MessageResponse(
        message="Verification email sent. Please check your inbox."
    )


# ================= GET CURRENT USER =================
@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    """
    logger.debug(f"Current user info requested: {current_user.username}")
    return UserResponse.model_validate(current_user)


# ================= LOGOUT =================
@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_user)
):
    """
    Logout user (client should delete tokens).
    """
    logger.info(f"User logged out: {current_user.username}")
    return MessageResponse(
        message="Logged out successfully. Please delete your tokens on client side."
    )


# ================= ADMIN: VERIFY TEACHER =================
@router.post("/admin/verify-teacher/{user_id}", response_model=MessageResponse)
async def verify_teacher_account(
    user_id: int,
    current_user: User = Depends(get_current_admin),  # ✅ Dùng get_current_admin
    db: AsyncSession = Depends(get_db)
):
    """
    Admin endpoint to verify teacher accounts.
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.role != UserRole.TEACHER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not a teacher"
        )
    
    if user.is_active and user.is_verified:
        return MessageResponse(message=f"Teacher account {user.username} is already verified")
    
    user.is_active = True
    user.is_verified = True
    user.verified_by = current_user.id
    user.verified_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Teacher account verified: {user.username} by admin {current_user.username}")
    
    return MessageResponse(
        message=f"Teacher account {user.username} has been verified and activated"
    )
    # ================= WEBSOCKET AUTHENTICATION =================
async def get_current_user_ws(token: str) -> Optional[User]:
    """
    Authenticate WebSocket connection using JWT token.
    
    Args:
        token: JWT token from query parameter
        
    Returns:
        User object if authenticated, None otherwise
    """
    from app.core.database import AsyncSessionLocal
    from app.models.user import User
    from app.core.security import verify_token
    
    try:
        # Verify token
        payload = verify_token(token)
        if payload is None:
            logger.warning("WebSocket authentication failed: Invalid token")
            return None
            
        user_id = payload.get("sub")
        if user_id is None:
            logger.warning("WebSocket authentication failed: No user ID in token")
            return None
            
        # Get user from database
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select
            result = await db.execute(
                select(User).where(User.id == int(user_id))
            )
            user = result.scalar_one_or_none()
            
            if not user:
                logger.warning(f"WebSocket authentication failed: User {user_id} not found")
                return None
                
            if not user.is_active:
                logger.warning(f"WebSocket authentication failed: User {user.username} is inactive")
                return None
                
            logger.debug(f"WebSocket authenticated: {user.username} (ID: {user.id})")
            return user
            
    except Exception as e:
        logger.error(f"WebSocket authentication error: {e}")
        return None