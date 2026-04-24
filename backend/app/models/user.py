# backend/app/models/user.py

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum, Text, BigInteger
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from typing import Optional, List
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    """Vai trò người dùng"""
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"
    
    @classmethod
    def values(cls) -> List[str]:
        """Get all role values."""
        return [role.value for role in cls]
    
    @classmethod
    def is_valid(cls, role: str) -> bool:
        """Check if role string is valid."""
        return role.lower() in cls.values()


class User(Base):
    """User model for authentication and profile management."""
    
    __tablename__ = "users"
    
    # ================= Basic Info =================
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    
    # ================= Role and Status =================
    role = Column(Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # ================= Academic Info (for students) =================
    student_id = Column(String(20), nullable=True, index=True)
    class_name = Column(String(50), nullable=True)
    major = Column(String(100), nullable=True)
    enrollment_year = Column(Integer, nullable=True)
    
    # ================= Contact Info =================
    phone = Column(String(20), nullable=True)
    avatar_url = Column(Text, nullable=True)
    
    # ================= Security & Tracking =================
    login_count = Column(Integer, default=0, nullable=False)
    last_login_ip = Column(String(45), nullable=True)
    created_ip = Column(String(45), nullable=True)
    
    # Token management
    reset_token = Column(String(255), nullable=True)
    reset_token_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Account management
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verified_by = Column(Integer, nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    deleted_by = Column(Integer, nullable=True)
    
    # ================= Timestamps =================
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    last_activity = Column(DateTime(timezone=True), nullable=True)
    
    # ================= Relationships =================
    submissions = relationship(
        "Submission", 
        back_populates="user", 
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    
    problems_created = relationship(
        "Problem",
        back_populates="creator",
        foreign_keys="Problem.created_by",
        primaryjoin="User.id == Problem.created_by",  # ✅ Thêm primaryjoin
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    
    # Plagiarism reports where user is involved
    plagiarism_reports_as_user1 = relationship(
        "PlagiarismReport",
        foreign_keys="PlagiarismReport.user_id_1",
        back_populates="user1",
        lazy="selectin"
    )
    
    plagiarism_reports_as_user2 = relationship(
        "PlagiarismReport",
        foreign_keys="PlagiarismReport.user_id_2",
        back_populates="user2",
        lazy="selectin"
    )
    
    # ================= Helper Properties =================
    @property
    def is_student(self) -> bool:
        """Check if user is a student."""
        return self.role == UserRole.STUDENT
    
    @property
    def is_teacher(self) -> bool:
        """Check if user is a teacher."""
        return self.role == UserRole.TEACHER
    
    @property
    def is_admin(self) -> bool:
        """Check if user is an admin."""
        return self.role == UserRole.ADMIN
    
    @property
    def is_teacher_or_admin(self) -> bool:
        """Check if user is teacher or admin."""
        return self.is_teacher or self.is_admin
    
    @property
    def display_name(self) -> str:
        """Get display name (full_name or username)."""
        return self.full_name or self.username
    
    @property
    def is_online(self) -> bool:
        """Check if user is considered online (activity within last 5 minutes)."""
        if not self.last_activity:
            return False
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        return (now - self.last_activity) < timedelta(minutes=5)
    
    @property
    def plagiarism_flags_count(self) -> int:
        """Get number of plagiarism flags for this user."""
        return len(self.plagiarism_reports_as_user1) + len(self.plagiarism_reports_as_user2)
    
    @property
    def total_submissions_count(self) -> int:
        """Get total submissions count."""
        return len(self.submissions) if self.submissions else 0
    
    @property
    def accepted_submissions_count(self) -> int:
        """Get accepted submissions count."""
        if not self.submissions:
            return 0
        from app.models.submission import SubmissionStatus
        return sum(1 for s in self.submissions if s.status == SubmissionStatus.ACCEPTED)
    
    # ================= Helper Methods =================
    def to_dict(self, exclude_sensitive: bool = True) -> dict:
        """Convert user to dictionary."""
        data = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role.value,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "student_id": self.student_id,
            "class_name": self.class_name,
            "major": self.major,
            "enrollment_year": self.enrollment_year,
            "phone": self.phone,
            "avatar_url": self.avatar_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }
        
        if not exclude_sensitive:
            data.update({
                "hashed_password": self.hashed_password,
                "login_count": self.login_count,
                "last_login_ip": self.last_login_ip,
                "created_ip": self.created_ip,
            })
        
        return data
    
    def to_public_dict(self) -> dict:
        """Convert to public dictionary (no sensitive info)."""
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "avatar_url": self.avatar_url,
            "role": self.role.value,
            "is_online": self.is_online,
        }
    
    def update_last_activity(self):
        """Update last activity timestamp."""
        from datetime import datetime, timezone
        self.last_activity = datetime.now(timezone.utc)
    
    def increment_login_count(self, ip: str = None):
        """Increment login count and update last login info."""
        from datetime import datetime, timezone
        self.login_count += 1
        self.last_login = datetime.now(timezone.utc)
        if ip:
            self.last_login_ip = ip
    
    def soft_delete(self, deleted_by: int):
        """Soft delete user."""
        from datetime import datetime, timezone
        self.is_active = False
        self.deleted_at = datetime.now(timezone.utc)
        self.deleted_by = deleted_by
    
    def restore(self):
        """Restore soft-deleted user."""
        self.is_active = True
        self.deleted_at = None
        self.deleted_by = None
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role.value}', active={self.is_active})>"
    
    def __str__(self):
        return self.display_name


print("=" * 60)
print("✅ USER MODEL LOADED SUCCESSFULLY")
print(f"   Table: {User.__tablename__}")
print(f"   Roles: {[r.value for r in UserRole]}")
print("=" * 60)