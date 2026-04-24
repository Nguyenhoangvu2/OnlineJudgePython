# backend/app/models/plagiarism_report.py

from sqlalchemy import (
    Column, Integer, Float, DateTime, ForeignKey,
    Text, JSON, Boolean, Enum, UniqueConstraint, Index,
    String
)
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


class PlagiarismLevel(str, enum.Enum):
    """Mức độ đạo văn."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
    
    @classmethod
    def values(cls) -> List[str]:
        """Get all level values."""
        return [level.value for level in cls]
    
    @classmethod
    def from_score(cls, score: float) -> "PlagiarismLevel":
        """Get level from similarity score."""
        if score >= 0.85:
            return cls.VERY_HIGH
        elif score >= 0.7:
            return cls.HIGH
        elif score >= 0.5:
            return cls.MEDIUM
        elif score >= 0.3:
            return cls.LOW
        return cls.NONE
    
    @property
    def display_name(self) -> str:
        """Get Vietnamese display name."""
        names = {
            "none": "Không có đạo văn",
            "low": "Đạo văn mức độ thấp",
            "medium": "Đạo văn trung bình",
            "high": "Đạo văn cao",
            "very_high": "Đạo văn rất cao",
        }
        return names.get(self.value, "Không xác định")
    
    @property
    def color(self) -> str:
        """Get color for UI."""
        colors = {
            "none": "success",
            "low": "info",
            "medium": "warning",
            "high": "danger",
            "very_high": "dark",
        }
        return colors.get(self.value, "secondary")
    
    @property
    def icon(self) -> str:
        """Get icon for UI."""
        icons = {
            "none": "✅",
            "low": "⚠️",
            "medium": "⚠️⚠️",
            "high": "🔴",
            "very_high": "🔴🔴",
        }
        return icons.get(self.value, "❓")


class PlagiarismReport(Base):
    """Báo cáo đạo văn giữa hai bài nộp."""
    
    __tablename__ = "plagiarism_reports"
    
    __table_args__ = (
        UniqueConstraint("submission_id_1", "submission_id_2", name="uq_plagiarism_pair"),
        Index("idx_plagiarism_problem", "problem_id"),
        Index("idx_plagiarism_score", "similarity_score"),
        Index("idx_plagiarism_level", "level"),
        Index("idx_plagiarism_reviewed", "is_reviewed"),
        Index("idx_plagiarism_detected_at", "detected_at"),
    )

    # ================= Basic Info =================
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # ================= Problem =================
    problem_id = Column(
        Integer,
        ForeignKey("problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # ================= Submissions =================
    submission_id_1 = Column(
        Integer,
        ForeignKey("submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    submission_id_2 = Column(
        Integer,
        ForeignKey("submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # ================= User IDs (denormalized for faster queries) =================
    user_id_1 = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id_2 = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # ================= Similarity Scores =================
    similarity_score = Column(Float, nullable=False)  # 0-1, overall similarity
    structure_similarity = Column(Float, nullable=True)  # AST-based similarity
    token_similarity = Column(Float, nullable=True)  # Token-based similarity
    text_similarity = Column(Float, nullable=True)  # Text-based similarity (for comparison)
    
    # ================= Level =================
    level = Column(Enum(PlagiarismLevel), default=PlagiarismLevel.NONE, nullable=False)
    
    # ================= Detailed Data =================
    matched_nodes = Column(JSON, nullable=True)  # AST nodes that matched
    report_data = Column(JSON, nullable=True)  # Full report data
    
    # ================= Review Status =================
    is_reviewed = Column(Boolean, default=False, nullable=False, index=True)
    reviewer_id = Column(Integer, nullable=True)  # User ID who reviewed
    reviewer_notes = Column(Text, nullable=True)
    
    # ================= Actions =================
    action_taken = Column(String(50), nullable=True)  # warning, grade_zero, meeting, etc.
    
    # ================= Timestamps =================
    detected_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    
    # ================= Relationships =================
    problem = relationship("Problem", back_populates="plagiarism_reports")
    
    submission_1 = relationship(
        "Submission",
        foreign_keys=[submission_id_1],
        back_populates="plagiarism_as_source"
    )
    
    submission_2 = relationship(
        "Submission",
        foreign_keys=[submission_id_2],
        back_populates="plagiarism_as_target"
    )
    
    # User relationships (optional, can be uncommented when needed)
    user1 = relationship(
        "User",
        foreign_keys=[user_id_1],
        back_populates="plagiarism_reports_as_user1",
        lazy="selectin"
    )
    
    user2 = relationship(
        "User",
        foreign_keys=[user_id_2],
        back_populates="plagiarism_reports_as_user2",
        lazy="selectin"
    )
    
    # ================= Helper Properties =================
    @property
    def similarity_percentage(self) -> float:
        """Get similarity as percentage."""
        return round(self.similarity_score * 100, 2)
    
    @property
    def level_enum(self) -> PlagiarismLevel:
        """Get level as enum."""
        if isinstance(self.level, PlagiarismLevel):
            return self.level
        return PlagiarismLevel(self.level)
    
    @property
    def level_display(self) -> str:
        """Get Vietnamese level name."""
        return self.level_enum.display_name
    
    @property
    def level_color(self) -> str:
        """Get level color for UI."""
        return self.level_enum.color
    
    @property
    def level_icon(self) -> str:
        """Get level icon for UI."""
        return self.level_enum.icon
    
    @property
    def risk_level(self) -> str:
        """Get risk level (critical/high/medium/low/none)."""
        s = self.similarity_score
        if s >= 0.85:
            return "critical"
        elif s >= 0.7:
            return "high"
        elif s >= 0.5:
            return "medium"
        elif s >= 0.3:
            return "low"
        return "none"
    
    @property
    def is_high_risk(self) -> bool:
        """Check if this is high risk or critical."""
        return self.risk_level in ["high", "critical"]
    
    @property
    def requires_review(self) -> bool:
        """Check if this report requires manual review."""
        return self.similarity_score >= 0.5 and not self.is_reviewed
    
    @property
    def pair_key(self) -> str:
        """Get unique key for the submission pair."""
        return f"{min(self.submission_id_1, self.submission_id_2)}:{max(self.submission_id_1, self.submission_id_2)}"
    
    @property
    def users(self) -> Dict[str, Any]:
        """Get information about the two users."""
        return {
            "user_id_1": self.user_id_1,
            "user_id_2": self.user_id_2,
        }
    
    # ================= Helper Methods =================
    def update_level(self):
        """Update plagiarism level based on similarity score."""
        self.level = PlagiarismLevel.from_score(self.similarity_score)
    
    def mark_reviewed(self, reviewer_id: int = None, notes: str = None, action: str = None):
        """Mark report as reviewed."""
        self.is_reviewed = True
        if reviewer_id:
            self.reviewer_id = reviewer_id
        if notes:
            self.reviewer_notes = notes
        if action:
            self.action_taken = action
        self.reviewed_at = _utc_now()
    
    def set_similarities(self, overall: float, structure: float = None, token: float = None, text: float = None):
        """Set all similarity scores at once."""
        self.similarity_score = overall
        if structure is not None:
            self.structure_similarity = structure
        if token is not None:
            self.token_similarity = token
        if text is not None:
            self.text_similarity = text
        self.update_level()
    
    def set_matched_nodes(self, nodes: List[Dict[str, Any]]):
        """Set matched AST nodes."""
        self.matched_nodes = nodes
    
    def set_report_data(self, data: Dict[str, Any]):
        """Set full report data."""
        self.report_data = data
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of the plagiarism report."""
        return {
            "id": self.id,
            "problem_id": self.problem_id,
            "submission_id_1": self.submission_id_1,
            "submission_id_2": self.submission_id_2,
            "user_id_1": self.user_id_1,
            "user_id_2": self.user_id_2,
            "similarity_score": self.similarity_score,
            "similarity_percentage": self.similarity_percentage,
            "level": self.level.value,
            "level_display": self.level_display,
            "level_color": self.level_color,
            "risk_level": self.risk_level,
            "is_reviewed": self.is_reviewed,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
        }
    
    def to_dict(self, include_details: bool = False) -> Dict[str, Any]:
        """Convert report to dictionary."""
        data = self.get_summary()
        
        if include_details:
            data.update({
                "structure_similarity": self.structure_similarity,
                "token_similarity": self.token_similarity,
                "text_similarity": self.text_similarity,
                "matched_nodes": self.matched_nodes,
                "report_data": self.report_data,
                "reviewer_notes": self.reviewer_notes,
                "action_taken": self.action_taken,
            })
        
        return data
    
    def to_comparison_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for method comparison."""
        return {
            "ast_similarity": self.structure_similarity or self.similarity_score,
            "text_similarity": self.text_similarity or 0,
            "overall_similarity": self.similarity_score,
            "level": self.level.value,
        }
    
    def __repr__(self):
        return (
            f"<PlagiarismReport(id={self.id}, "
            f"submissions=({self.submission_id_1}, {self.submission_id_2}), "
            f"similarity={self.similarity_percentage}%, "
            f"level='{self.level.value}', "
            f"reviewed={self.is_reviewed})>"
        )
    
    def __str__(self):
        return f"Plagiarism #{self.id}: {self.similarity_percentage}% - {self.level_display}"


# ================= HELPER FUNCTIONS =================
def create_plagiarism_report(
    problem_id: int,
    submission_id_1: int,
    submission_id_2: int,
    user_id_1: int,
    user_id_2: int,
    similarity_score: float,
    structure_similarity: float = None,
    token_similarity: float = None,
    text_similarity: float = None,
    matched_nodes: List[Dict] = None,
    report_data: Dict = None,
) -> PlagiarismReport:
    """Factory function to create a plagiarism report."""
    report = PlagiarismReport(
        problem_id=problem_id,
        submission_id_1=submission_id_1,
        submission_id_2=submission_id_2,
        user_id_1=user_id_1,
        user_id_2=user_id_2,
        similarity_score=similarity_score,
        structure_similarity=structure_similarity,
        token_similarity=token_similarity,
        text_similarity=text_similarity,
        matched_nodes=matched_nodes,
        report_data=report_data,
    )
    report.update_level()
    return report


print("=" * 60)
print("✅ PLAGIARISM REPORT MODEL LOADED SUCCESSFULLY")
print(f"   Table: {PlagiarismReport.__tablename__}")
print(f"   Levels: {[l.value for l in PlagiarismLevel]}")
print("=" * 60)