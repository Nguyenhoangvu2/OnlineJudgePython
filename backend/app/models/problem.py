# backend/app/models/problem.py

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, Boolean, Enum, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import json
import enum

from app.core.database import Base


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class ProblemDifficulty(str, enum.Enum):
    """Độ khó của bài toán."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    
    @classmethod
    def values(cls) -> List[str]:
        return [d.value for d in cls]
    
    @classmethod
    def from_string(cls, value: str) -> "ProblemDifficulty":
        for diff in cls:
            if diff.value == value.lower():
                return diff
        return cls.EASY
    
    @property
    def display_name(self) -> str:
        names = {"easy": "Dễ", "medium": "Trung bình", "hard": "Khó"}
        return names.get(self.value, self.value)
    
    @property
    def icon(self) -> str:
        icons = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
        return icons.get(self.value, "⚪")
    
    @property
    def color(self) -> str:
        colors = {"easy": "success", "medium": "warning", "hard": "danger"}
        return colors.get(self.value, "secondary")


class Problem(Base):
    """Bài toán lập trình."""
    
    __tablename__ = "problems"
    
    __table_args__ = (
        Index("idx_problems_difficulty", "difficulty"),
        Index("idx_problems_is_public", "is_public"),
        Index("idx_problems_created_by", "created_by"),
        Index("idx_problems_title_search", "title"),
    )

    # ================= Basic Info =================
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    short_description = Column(Text, nullable=True)
    
    # ================= Input/Output Specification =================
    input_description = Column(Text, nullable=True)
    output_description = Column(Text, nullable=True)
    
    # ================= Sample Testcases =================
    sample_input = Column(Text, nullable=True)
    sample_output = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)
    
    # ================= Constraints & Resource Limits =================
    constraints = Column(Text, nullable=True)
    
    # ✅ SỬA: time_limit (giây)
    time_limit = Column(Float, default=1.0, nullable=False)
    
    # ✅ SỬA: memory_limit từ 256 → 128 (theo đề cương)
    memory_limit = Column(Integer, default=128, nullable=False)
    
    # ✅ THÊM: cpu_limit (theo đề cương yêu cầu < 0.5 Core)
    cpu_limit = Column(Float, default=0.5, nullable=False)
    
    # ================= Difficulty and Tags =================
    difficulty = Column(Enum(ProblemDifficulty), default=ProblemDifficulty.EASY, nullable=False)
    tags = Column(Text, nullable=True)
    default_score = Column(Integer, default=100, nullable=False)
    
    # ================= Statistics =================
    total_submissions = Column(Integer, default=0, nullable=False)
    accepted_submissions = Column(Integer, default=0, nullable=False)
    solved_count = Column(Integer, default=0, nullable=False)
    
    # ================= Visibility =================
    is_public = Column(Boolean, default=True, nullable=False, index=True)
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    is_featured = Column(Boolean, default=False, nullable=False)
    
    # ================= Creator =================
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=False, index=True)
    
    # ================= Metadata =================
    source = Column(String(200), nullable=True)
    hint = Column(Text, nullable=True)
    
    # ================= Timestamps =================
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    
    # ================= Relationships =================
    creator = relationship("User", back_populates="problems_created")
    testcases = relationship(
        "TestCase", 
        back_populates="problem", 
        cascade="all, delete-orphan",
        order_by="TestCase.sort_order"
    )
    submissions = relationship("Submission", back_populates="problem", cascade="all, delete-orphan")
    plagiarism_reports = relationship("PlagiarismReport", back_populates="problem", cascade="all, delete-orphan")
    
    # ================= Helper Properties =================
    @property
    def acceptance_rate(self) -> float:
        if not self.total_submissions:
            return 0.0
        return round((self.accepted_submissions / self.total_submissions) * 100, 2)
    
    @property
    def difficulty_enum(self) -> ProblemDifficulty:
        if isinstance(self.difficulty, ProblemDifficulty):
            return self.difficulty
        return ProblemDifficulty.from_string(self.difficulty)
    
    @property
    def difficulty_display(self) -> str:
        return self.difficulty_enum.display_name
    
    @property
    def difficulty_icon(self) -> str:
        return self.difficulty_enum.icon
    
    @property
    def difficulty_color(self) -> str:
        return self.difficulty_enum.color
    
    @property
    def tags_list(self) -> List[str]:
        if not self.tags:
            return []
        try:
            tags = json.loads(self.tags)
            if isinstance(tags, list):
                return tags
            return [tag.strip() for tag in self.tags.split(",") if tag.strip()]
        except (json.JSONDecodeError, TypeError):
            return [tag.strip() for tag in self.tags.split(",") if tag.strip()]
    
    @property
    def tags_count(self) -> int:
        return len(self.tags_list)
    
    @property
    def has_sample_testcases(self) -> bool:
        return bool(self.sample_input and self.sample_output)
    
    @property
    def is_new(self) -> bool:
        if not self.created_at:
            return False
        now = _utc_now()
        created = self.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        delta = now - created
        return delta.days < 7
    
    @property
    def is_popular(self) -> bool:
        return self.total_submissions > 100
    
    @property
    def difficulty_score(self) -> int:
        scores = {
            ProblemDifficulty.EASY: 1,
            ProblemDifficulty.MEDIUM: 2,
            ProblemDifficulty.HARD: 3,
        }
        return scores.get(self.difficulty_enum, 1)
    
    # ================= Helper Methods =================
    def set_tags(self, tags_list: List[str]):
        if tags_list:
            clean_tags = [t.strip() for t in tags_list if t and t.strip()]
            self.tags = json.dumps(clean_tags)
        else:
            self.tags = None
    
    def add_tag(self, tag: str):
        current = self.tags_list
        if tag not in current:
            current.append(tag)
            self.set_tags(current)
    
    def remove_tag(self, tag: str):
        current = self.tags_list
        if tag in current:
            current.remove(tag)
            self.set_tags(current)
    
    def increment_submissions(self, is_accepted: bool = False):
        self.total_submissions = (self.total_submissions or 0) + 1
        if is_accepted:
            self.accepted_submissions = (self.accepted_submissions or 0) + 1
    
    def increment_solved(self):
        self.solved_count = (self.solved_count or 0) + 1
    
    def publish(self):
        self.is_public = True
        self.published_at = _utc_now()
    
    def unpublish(self):
        self.is_public = False
    
    def soft_delete(self):
        self.is_deleted = True
    
    def restore(self):
        self.is_deleted = False
    
    async def update_statistics(self, db_session):
        from sqlalchemy import select, func
        from app.models.submission import Submission, SubmissionStatus
        
        total_result = await db_session.execute(
            select(func.count(Submission.id)).where(Submission.problem_id == self.id)
        )
        self.total_submissions = total_result.scalar() or 0
        
        accepted_result = await db_session.execute(
            select(func.count(Submission.id)).where(
                Submission.problem_id == self.id,
                Submission.status == SubmissionStatus.ACCEPTED
            )
        )
        self.accepted_submissions = accepted_result.scalar() or 0
        
        solved_result = await db_session.execute(
            select(func.count(func.distinct(Submission.user_id))).where(
                Submission.problem_id == self.id,
                Submission.status == SubmissionStatus.ACCEPTED
            )
        )
        self.solved_count = solved_result.scalar() or 0
        
        await db_session.flush()
    
    def to_dict(self, include_testcases: bool = False, include_creator: bool = False) -> Dict[str, Any]:
        data = {
            "id": self.id,
            "title": self.title,
            "short_description": self.short_description,
            "description": self.description,
            "input_description": self.input_description,
            "output_description": self.output_description,
            "sample_input": self.sample_input,
            "sample_output": self.sample_output,
            "explanation": self.explanation,
            "constraints": self.constraints,
            "time_limit": self.time_limit,
            "memory_limit": self.memory_limit,
            "cpu_limit": self.cpu_limit,  # ✅ THÊM
            "difficulty": self.difficulty_enum.value,
            "difficulty_display": self.difficulty_display,
            "difficulty_icon": self.difficulty_icon,
            "difficulty_color": self.difficulty_color,
            "tags": self.tags_list,
            "default_score": self.default_score,
            "total_submissions": self.total_submissions,
            "accepted_submissions": self.accepted_submissions,
            "solved_count": self.solved_count,
            "acceptance_rate": self.acceptance_rate,
            "is_public": self.is_public,
            "is_featured": self.is_featured,
            "source": self.source,
            "hint": self.hint,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "is_new": self.is_new,
            "is_popular": self.is_popular,
        }
        
        if include_creator and self.creator:
            data["creator"] = {
                "id": self.creator.id,
                "username": self.creator.username,
                "full_name": self.creator.full_name,
            }
        
        if include_testcases:
            data["testcases"] = [tc.to_dict() for tc in self.testcases]
        
        return data
    
    def to_public_dict(self) -> Dict[str, Any]:
        data = self.to_dict()
        data.pop("hint", None)
        return data
    
    def __repr__(self):
        return f"<Problem(id={self.id}, title='{self.title}', difficulty='{self.difficulty_enum.value}', public={self.is_public})>"
    
    def __str__(self):
        return f"{self.id}. {self.title} [{self.difficulty_display}]"


print("=" * 60)
print("✅ PROBLEM MODEL LOADED SUCCESSFULLY")
print(f"   Table: {Problem.__tablename__}")
print(f"   Resource limits: time={Problem.time_limit.default.arg}s, "
      f"memory={Problem.memory_limit.default.arg}MB, "
      f"cpu={Problem.cpu_limit.default.arg} cores")  # ✅ THÊM
print(f"   Difficulties: {[d.value for d in ProblemDifficulty]}")
print("=" * 60)