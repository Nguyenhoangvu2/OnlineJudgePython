# backend/app/schemas/auth.py

from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator, model_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum
import re


# ========== Enums ==========

class UserRoleEnum(str, Enum):
    """Vai trò người dùng."""
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"
    
    @property
    def display_name(self) -> str:
        """Get Vietnamese display name."""
        names = {
            "student": "Sinh viên",
            "teacher": "Giảng viên",
            "admin": "Quản trị viên",
        }
        return names.get(self.value, self.value)


# ========== Request Schemas ==========

class UserCreate(BaseModel):
    """Đăng ký tài khoản mới."""
    username: str = Field(..., description="Tên đăng nhập", min_length=3, max_length=50)
    email: EmailStr = Field(..., description="Địa chỉ email")
    password: str = Field(..., description="Mật khẩu", min_length=6)
    full_name: Optional[str] = Field(None, description="Họ và tên", max_length=100)
    role: str = Field("student", description="Vai trò (student/teacher)")
    
    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format."""
        if not re.match(r"^[a-zA-Z0-9_]{3,50}$", v):
            raise ValueError("Username must contain only letters, numbers, and underscore")
        return v.lower()
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v
    
    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role."""
        allowed = ["student", "teacher"]
        if v.lower() not in allowed:
            raise ValueError(f"Role must be one of {allowed}")
        return v.lower()
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "john_doe",
                "email": "john@example.com",
                "password": "password123",
                "full_name": "John Doe",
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
                "username": "john_doe",
                "password": "password123"
            }
        }
    )


class UserUpdate(BaseModel):
    """Cập nhật thông tin user."""
    full_name: Optional[str] = Field(None, max_length=100)
    student_id: Optional[str] = Field(None, max_length=20)
    class_name: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = Field(None)
    
    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        """Validate phone number."""
        if v:
            if not re.match(r"^[0-9]{10,15}$", v):
                raise ValueError("Invalid phone number")
        return v


class ChangePasswordRequest(BaseModel):
    """Đổi mật khẩu."""
    old_password: str = Field(..., description="Mật khẩu cũ")
    new_password: str = Field(..., description="Mật khẩu mới", min_length=6)
    confirm_password: str = Field(..., description="Xác nhận mật khẩu mới")
    
    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        """Validate new password strength."""
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v
    
    @model_validator(mode="after")
    def passwords_match(self) -> "ChangePasswordRequest":
        """Check if passwords match."""
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ForgotPasswordRequest(BaseModel):
    """Quên mật khẩu."""
    email: EmailStr = Field(..., description="Email đăng ký")


class ResetPasswordRequest(BaseModel):
    """Đặt lại mật khẩu."""
    token: str = Field(..., description="Reset token từ email")
    new_password: str = Field(..., description="Mật khẩu mới", min_length=6)
    confirm_password: str = Field(..., description="Xác nhận mật khẩu")
    
    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        """Check if passwords match."""
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class RefreshTokenRequest(BaseModel):
    """Làm mới token."""
    refresh_token: str = Field(..., description="Refresh token")


class EmailVerificationRequest(BaseModel):
    """Xác thực email."""
    token: str = Field(..., description="Verification token")


# ========== Response Schemas ==========

class UserResponse(BaseModel):
    """Thông tin user (public)."""
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRoleEnum
    is_active: bool = True
    is_verified: bool = False
    
    student_id: Optional[str] = None
    class_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    
    created_at: datetime
    last_login: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class UserDetailResponse(UserResponse):
    """Thông tin user chi tiết (admin)."""
    login_count: int = 0
    last_login_ip: Optional[str] = None
    created_ip: Optional[str] = None


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    refresh_token: str
    expires_in: int = 1800  # 30 minutes
    token_type: str = "bearer"
    user: Optional[UserResponse] = None


class MessageResponse(BaseModel):
    """Response tin nhắn đơn giản."""
    message: str
    details: Optional[dict] = None


# ========== Admin Schemas ==========

class UserRoleUpdate(BaseModel):
    """Cập nhật role user (admin)."""
    role: UserRoleEnum = Field(..., description="Role mới")


class UserStatusUpdate(BaseModel):
    """Cập nhật trạng thái user (admin)."""
    is_active: bool = Field(..., description="Trạng thái hoạt động")
# backend/app/schemas/auth.py

# ========== Update Profile Schemas ==========

class UserUpdate(BaseModel):
    """Cập nhật thông tin user."""
    full_name: Optional[str] = Field(None, max_length=100, description="Họ và tên")
    student_id: Optional[str] = Field(None, max_length=20, description="Mã số sinh viên")
    class_name: Optional[str] = Field(None, max_length=50, description="Lớp")
    phone: Optional[str] = Field(None, max_length=20, description="Số điện thoại")
    avatar_url: Optional[str] = Field(None, description="URL ảnh đại diện")
    
    model_config = ConfigDict(from_attributes=True)

class UserListResponse(BaseModel):
    """Danh sách user (có phân trang)."""
    items: List[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ========== User Stats Schemas ==========

class UserStatsResponse(BaseModel):
    """Thống kê của user."""
    user_id: int
    username: str
    full_name: Optional[str] = None
    
    total_submissions: int = 0
    accepted_submissions: int = 0
    solved_problems: int = 0
    acceptance_rate: float = 0.0
    
    # Plagiarism stats
    plagiarism_flags: int = 0
    average_plagiarism_score: float = 0.0
    plagiarism_risk_level: str = "none"
    
    # Ranking
    rank: Optional[int] = None
    total_users: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class LeaderboardEntry(BaseModel):
    """Bảng xếp hạng."""
    user_id: int
    username: str
    full_name: Optional[str] = None
    solved_count: int = 0
    total_submissions: int = 0
    acceptance_rate: float = 0.0
    rank: int
    
    model_config = ConfigDict(from_attributes=True)


class PlagiarismLeaderboardEntry(BaseModel):
    """Bảng xếp hạng đạo văn."""
    user_id: int
    username: str
    full_name: Optional[str] = None
    total_submissions: int = 0
    plagiarism_flags: int = 0
    average_plagiarism_score: float = 0.0
    risk_level: str = "none"
    
    model_config = ConfigDict(from_attributes=True)


print("=" * 60)
print("✅ AUTH SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: UserCreate, UserLogin, UserResponse, Token, etc.")
print("=" * 60)