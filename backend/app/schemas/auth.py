# backend/app/schemas/auth.py

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional, Any      
from datetime import datetime, timezone
import re
from enum import Enum

from app.models.user import UserRole


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ========== Enums ==========

class TokenType(str, Enum):
    """Loại token."""
    ACCESS = "access"
    REFRESH = "refresh"
    RESET = "reset"
    VERIFICATION = "verification"


# ========== Request Schemas ==========

class UserCreate(BaseModel):
    """Đăng ký tài khoản mới."""
    username: str = Field(..., min_length=3, max_length=50, description="Tên đăng nhập")
    email: EmailStr = Field(..., description="Địa chỉ email")
    password: str = Field(..., min_length=6, max_length=100, description="Mật khẩu")
    full_name: Optional[str] = Field(None, max_length=100, description="Họ và tên")
    student_id: Optional[str] = Field(None, max_length=20, description="Mã số sinh viên")
    class_name: Optional[str] = Field(None, max_length=50, description="Lớp")
    phone: Optional[str] = Field(None, max_length=20, description="Số điện thoại")
    role: Optional[str] = Field("student", description="Quyền hạn: student, teacher")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format."""
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Username chỉ được chứa chữ cái, số và dấu gạch dưới")
        if len(v) < 3:
            raise ValueError("Username phải có ít nhất 3 ký tự")
        if len(v) > 50:
            raise ValueError("Username không được quá 50 ký tự")
        return v.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 6:
            raise ValueError("Mật khẩu phải có ít nhất 6 ký tự")
        if len(v) > 100:
            raise ValueError("Mật khẩu không được quá 100 ký tự")
        if not re.search(r"[A-Za-z]", v):
            raise ValueError("Mật khẩu phải chứa ít nhất 1 chữ cái")
        if not re.search(r"\d", v):
            raise ValueError("Mật khẩu phải chứa ít nhất 1 chữ số")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: Optional[str]) -> str:
        """Validate role."""
        if v is None:
            return "student"
        valid_roles = ["student", "teacher"]
        v_lower = v.lower()
        if v_lower not in valid_roles:
            raise ValueError(f"Role phải là một trong: {', '.join(valid_roles)}")
        return v_lower

    @field_validator("student_id")
    @classmethod
    def validate_student_id(cls, v: Optional[str]) -> Optional[str]:
        """Validate student ID format."""
        if v is not None and v.strip():
            if not re.match(r"^[0-9]{8,10}$", v):
                raise ValueError("Mã số sinh viên phải là số, từ 8-10 chữ số")
            return v.strip()
        return v

    @field_validator("class_name")
    @classmethod
    def validate_class_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate class name."""
        if v is not None and v.strip():
            if len(v) > 50:
                raise ValueError("Tên lớp không được quá 50 ký tự")
            return v.strip()
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        """Validate phone number."""
        if v is not None and v.strip():
            if not re.match(r"^[0-9]{10,15}$", v):
                raise ValueError("Số điện thoại phải là số, từ 10-15 chữ số")
            return v.strip()
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "student1",
                "email": "student1@example.com",
                "password": "password123",
                "full_name": "Nguyễn Văn A",
                "student_id": "20210001",
                "class_name": "CNTT-K62",
                "phone": "0912345678",
                "role": "student"
            }
        }
    )


class UserLogin(BaseModel):
    """Đăng nhập."""
    username: str = Field(..., description="Tên đăng nhập hoặc email")
    password: str = Field(..., description="Mật khẩu")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "student1",
                "password": "password123"
            }
        }
    )


class ChangePasswordRequest(BaseModel):
    """Đổi mật khẩu."""
    old_password: str = Field(..., description="Mật khẩu cũ")
    new_password: str = Field(..., min_length=6, max_length=100, description="Mật khẩu mới")
    confirm_password: str = Field(..., description="Xác nhận mật khẩu mới")

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Check if passwords match."""
        new_password = info.data.get("new_password")
        if new_password and v != new_password:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return v

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        """Validate new password strength."""
        if len(v) < 6:
            raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự")
        if len(v) > 100:
            raise ValueError("Mật khẩu mới không được quá 100 ký tự")
        if not re.search(r"[A-Za-z]", v):
            raise ValueError("Mật khẩu mới phải chứa ít nhất 1 chữ cái")
        if not re.search(r"\d", v):
            raise ValueError("Mật khẩu mới phải chứa ít nhất 1 chữ số")
        return v


class ForgotPasswordRequest(BaseModel):
    """Quên mật khẩu."""
    email: EmailStr = Field(..., description="Email đăng ký")


class ResetPasswordRequest(BaseModel):
    """Đặt lại mật khẩu."""
    token: str = Field(..., description="Reset token từ email")
    new_password: str = Field(..., min_length=6, max_length=100, description="Mật khẩu mới")
    confirm_password: str = Field(..., description="Xác nhận mật khẩu mới")

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Check if passwords match."""
        new_password = info.data.get("new_password")
        if new_password and v != new_password:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return v

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        """Validate new password strength."""
        if len(v) < 6:
            raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự")
        if not re.search(r"[A-Za-z]", v):
            raise ValueError("Mật khẩu mới phải chứa ít nhất 1 chữ cái")
        if not re.search(r"\d", v):
            raise ValueError("Mật khẩu mới phải chứa ít nhất 1 chữ số")
        return v


class RefreshTokenRequest(BaseModel):
    """Làm mới token."""
    refresh_token: str = Field(..., description="Refresh token")


class EmailVerificationRequest(BaseModel):
    """Xác thực email."""
    token: str = Field(..., description="Verification token từ email")


class ResendVerificationRequest(BaseModel):
    """Gửi lại email xác thực."""
    email: EmailStr = Field(..., description="Email cần xác thực")


# ========== Response Schemas ==========

class UserResponse(BaseModel):
    """Thông tin người dùng (response)."""
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRole
    student_id: Optional[str] = None
    class_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    role_display: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        """Post-initialization processing."""
        if self.role:
            role_map = {
                UserRole.STUDENT: "Sinh viên",
                UserRole.TEACHER: "Giảng viên",
                UserRole.ADMIN: "Quản trị viên",
            }
            self.role_display = role_map.get(self.role, self.role.value)


class UserDetailResponse(UserResponse):
    """Thông tin người dùng chi tiết (cho admin)."""
    login_count: int = 0
    last_login_ip: Optional[str] = None
    created_ip: Optional[str] = None


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 1800  # 30 minutes
    user: Optional[UserResponse] = None


class TokenData(BaseModel):
    """Payload của JWT token."""
    sub: str
    username: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None
    iat: Optional[int] = None
    type: Optional[str] = None
    jti: Optional[str] = None  # JWT ID


class MessageResponse(BaseModel):
    """Response thông báo đơn giản."""
    message: str
    success: bool = True
    details: Optional[dict] = None


class ErrorResponse(BaseModel):
    """Response lỗi chi tiết."""
    detail: str
    success: bool = False
    code: Optional[str] = None
    timestamp: datetime = Field(default_factory=_utc_now)


class ValidationErrorResponse(ErrorResponse):
    """Response lỗi validation."""
    errors: dict = Field(default_factory=dict, description="Chi tiết lỗi từng field")


# ========== Admin Schemas ==========

class UserRoleUpdate(BaseModel):
    """Cập nhật role user (admin)."""
    role: str = Field(..., description="Role mới: student, teacher, admin")
    
    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role."""
        valid_roles = ["student", "teacher", "admin"]
        if v.lower() not in valid_roles:
            raise ValueError(f"Role phải là một trong: {', '.join(valid_roles)}")
        return v.lower()


class UserStatusUpdate(BaseModel):
    """Cập nhật trạng thái user (admin)."""
    is_active: bool = Field(..., description="Trạng thái hoạt động")
    reason: Optional[str] = Field(None, description="Lý do thay đổi trạng thái")

class UserUpdate(BaseModel):
    """Cập nhật thông tin user."""
    full_name: Optional[str] = Field(None, max_length=100, description="Họ và tên")
    student_id: Optional[str] = Field(None, max_length=20, description="Mã số sinh viên")
    class_name: Optional[str] = Field(None, max_length=50, description="Lớp")
    phone: Optional[str] = Field(None, max_length=20, description="Số điện thoại")
    avatar_url: Optional[str] = Field(None, description="URL ảnh đại diện")
    
    model_config = ConfigDict(from_attributes=True)

# ========== Export ==========

__all__ = [
    # Enums
    "TokenType",
    
    # Request schemas
    "UserCreate",
    "UserLogin",
    "ChangePasswordRequest",
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
    "RefreshTokenRequest",
    "EmailVerificationRequest",
    "ResendVerificationRequest",
    
    # Response schemas
    "UserResponse",
    "UserDetailResponse",
    "Token",
    "TokenData",
    "MessageResponse",
    "ErrorResponse",
    "ValidationErrorResponse",
    
    # Admin schemas
    "UserRoleUpdate",
    "UserStatusUpdate",
]


print("=" * 60)
print("✅ AUTH SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: UserCreate, UserLogin, Token, UserResponse, etc.")
print("=" * 60)