# backend/app/models/submission.py

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    Enum,
    Index,
    UniqueConstraint,
    Boolean,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import enum

from app.core.database import Base


class SubmissionStatus(str, enum.Enum):
    """Trạng thái bài nộp"""
    PENDING = "pending"
    JUDGING = "judging"
    ACCEPTED = "accepted"
    WRONG_ANSWER = "wrong_answer"
    TIME_LIMIT_EXCEEDED = "time_limit_exceeded"
    MEMORY_LIMIT_EXCEEDED = "memory_limit_exceeded"
    RUNTIME_ERROR = "runtime_error"
    COMPILATION_ERROR = "compilation_error"
    INTERNAL_ERROR = "internal_error"
    
    @classmethod
    def is_final(cls, status: "SubmissionStatus") -> bool:
        """Check if status is final (no more changes)."""
        return status not in [cls.PENDING, cls.JUDGING]
    
    @classmethod
    def is_success(cls, status: "SubmissionStatus") -> bool:
        """Check if status represents success."""
        return status == cls.ACCEPTED
    
    @classmethod
    def is_error(cls, status: "SubmissionStatus") -> bool:
        """Check if status represents an error."""
        return status in [
            cls.WRONG_ANSWER,
            cls.TIME_LIMIT_EXCEEDED,
            cls.MEMORY_LIMIT_EXCEEDED,
            cls.RUNTIME_ERROR,
            cls.COMPILATION_ERROR,
            cls.INTERNAL_ERROR,
        ]


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class Submission(Base):
    """Bài nộp của người dùng."""
    
    __tablename__ = "submissions"
    
    __table_args__ = (
        Index("idx_submissions_user_id", "user_id"),
        Index("idx_submissions_problem_id", "problem_id"),
        Index("idx_submissions_status", "status"),
        Index("idx_submissions_submitted_at", "submitted_at"),
        Index("idx_submissions_user_problem", "user_id", "problem_id"),
        Index("idx_submissions_status_created", "status", "submitted_at"),
    )

    # ================= Basic Info =================
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True)

    # ================= Code =================
    code = Column(Text, nullable=False)
    language = Column(String(20), default="python", nullable=False)
    
    # Code metadata
    code_length = Column(Integer, nullable=True)  # Characters count
    
    # ================= Result =================
    status = Column(Enum(SubmissionStatus), default=SubmissionStatus.PENDING, nullable=False)
    score = Column(Float, default=0, nullable=False)
    
    # ================= Performance =================
    execution_time = Column(Float, nullable=True)  # milliseconds (total)
    memory_used = Column(Integer, nullable=True)   # KB (peak)
    
    # ================= Error Details =================
    error_message = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)  # Standard error output
    compiler_output = Column(Text, nullable=True)  # Compiler messages
    
    # ================= Test Results Summary =================
    passed_testcases = Column(Integer, default=0, nullable=False)
    total_testcases = Column(Integer, default=0, nullable=False)
    
    # ================= Plagiarism =================
    plagiarism_score = Column(Float, nullable=True)  # 0-1 similarity score
    plagiarism_checked = Column(Boolean, default=False, nullable=False)
    
    # ================= Judge Metadata =================
    judged_by_worker = Column(String(100), nullable=True)  # Worker ID that processed
    retry_count = Column(Integer, default=0, nullable=False)
    
    # ================= Timestamps =================
    submitted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    judged_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # ================= Relationships =================
    user = relationship("User", back_populates="submissions")
    problem = relationship("Problem", back_populates="submissions")
    
    test_results = relationship(
        "SubmissionResult",
        back_populates="submission",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    
    plagiarism_as_source = relationship(
        "PlagiarismReport",
        foreign_keys="PlagiarismReport.submission_id_1",
        back_populates="submission_1",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    
    plagiarism_as_target = relationship(
        "PlagiarismReport",
        foreign_keys="PlagiarismReport.submission_id_2",
        back_populates="submission_2",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    
    # ================= Helper Properties =================
    @property
    def is_accepted(self) -> bool:
        """Check if submission is accepted."""
        return self.status == SubmissionStatus.ACCEPTED
    
    @property
    def is_pending(self) -> bool:
        """Check if submission is pending."""
        return self.status == SubmissionStatus.PENDING
    
    @property
    def is_judging(self) -> bool:
        """Check if submission is being judged."""
        return self.status == SubmissionStatus.JUDGING
    
    @property
    def is_finished(self) -> bool:
        """Check if judging is finished."""
        return self.status not in [SubmissionStatus.PENDING, SubmissionStatus.JUDGING]
    
    @property
    def is_failed(self) -> bool:
        """Check if submission failed."""
        return self.status in [
            SubmissionStatus.WRONG_ANSWER,
            SubmissionStatus.TIME_LIMIT_EXCEEDED,
            SubmissionStatus.MEMORY_LIMIT_EXCEEDED,
            SubmissionStatus.RUNTIME_ERROR,
            SubmissionStatus.COMPILATION_ERROR,
            SubmissionStatus.INTERNAL_ERROR,
        ]
    
    @property
    def acceptance_rate(self) -> float:
        """Calculate acceptance rate for this submission."""
        if self.total_testcases == 0:
            return 0.0
        return (self.passed_testcases / self.total_testcases) * 100
    
    @property
    def execution_time_ms(self) -> float:
        """Get execution time in milliseconds."""
        return self.execution_time or 0.0
    
    @property
    def memory_used_mb(self) -> float:
        """Get memory used in MB."""
        if self.memory_used:
            return self.memory_used / 1024
        return 0.0
    
    @property
    def is_plagiarized(self) -> bool:
        """Check if submission is flagged for plagiarism."""
        return self.plagiarism_score is not None and self.plagiarism_score > 0.7
    
    @property
    def plagiarism_risk(self) -> str:
        """Get plagiarism risk level."""
        if self.plagiarism_score is None:
            return "unknown"
        if self.plagiarism_score >= 0.7:
            return "high"
        if self.plagiarism_score >= 0.5:
            return "medium"
        if self.plagiarism_score >= 0.3:
            return "low"
        return "very_low"
    
    # ================= Helper Methods =================
    def mark_as_judging(self, worker_id: str = None):
        """Mark submission as being judged."""
        self.status = SubmissionStatus.JUDGING
        if worker_id:
            self.judged_by_worker = worker_id
    
    def mark_as_accepted(self, execution_time: float = None, memory_used: int = None):
        """Mark submission as accepted."""
        self.status = SubmissionStatus.ACCEPTED
        self.score = 100.0
        if execution_time:
            self.execution_time = execution_time
        if memory_used:
            self.memory_used = memory_used
        self.judged_at = _utc_now()
    
    def mark_as_failed(self, status: SubmissionStatus, error_message: str = None, stderr: str = None):
        """Mark submission as failed with specific error."""
        self.status = status
        self.score = 0
        if error_message:
            self.error_message = error_message
        if stderr:
            self.stderr = stderr
        self.judged_at = _utc_now()
    
    def update_test_results(self, passed: int, total: int):
        """Update test results summary."""
        self.passed_testcases = passed
        self.total_testcases = total
        if total > 0:
            self.score = (passed / total) * 100
    
    def increment_retry(self):
        """Increment retry count."""
        self.retry_count += 1
    
    def to_dict(self, include_code: bool = False) -> Dict[str, Any]:
        """Convert submission to dictionary."""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "problem_id": self.problem_id,
            "status": self.status.value,
            "score": self.score,
            "execution_time_ms": self.execution_time_ms,
            "memory_used_kb": self.memory_used,
            "memory_used_mb": self.memory_used_mb,
            "passed_testcases": self.passed_testcases,
            "total_testcases": self.total_testcases,
            "acceptance_rate": self.acceptance_rate,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "judged_at": self.judged_at.isoformat() if self.judged_at else None,
            "is_accepted": self.is_accepted,
        }
        
        if include_code:
            data["code"] = self.code
            data["language"] = self.language
        
        if self.error_message:
            data["error_message"] = self.error_message
        
        if self.plagiarism_score:
            data["plagiarism_score"] = self.plagiarism_score
            data["plagiarism_risk"] = self.plagiarism_risk
        
        return data
    
    def __repr__(self):
        return (
            f"<Submission(id={self.id}, user_id={self.user_id}, "
            f"problem_id={self.problem_id}, status='{self.status.value}', "
            f"score={self.score})>"
        )
    
    def __str__(self):
        return f"Submission #{self.id} - {self.status.value} ({self.score:.1f}%)"


class SubmissionResult(Base):
    """Kết quả chi tiết cho từng testcase."""
    
    __tablename__ = "submission_results"
    
    __table_args__ = (
        UniqueConstraint("submission_id", "testcase_id", name="uq_submission_testcase"),
        Index("idx_submission_results_submission_id", "submission_id"),
        Index("idx_submission_results_testcase_id", "testcase_id"),
        Index("idx_submission_results_status", "status"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    submission_id = Column(
        Integer,
        ForeignKey("submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    testcase_id = Column(
        Integer,
        ForeignKey("testcases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ================= Result =================
    status = Column(Enum(SubmissionStatus), nullable=False)
    passed = Column(Boolean, default=False, nullable=False)  # Convenience flag
    
    # ================= Output =================
    actual_output = Column(Text, nullable=True)
    expected_output = Column(Text, nullable=True)
    
    # ================= Performance =================
    execution_time = Column(Float, nullable=True)  # milliseconds
    memory_used = Column(Integer, nullable=True)   # KB
    
    # ================= Error =================
    error_message = Column(Text, nullable=True)
    
    # ================= Points =================
    points_earned = Column(Float, default=0, nullable=False)
    
    # ================= Timestamp =================
    judged_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # ================= Relationships =================
    submission = relationship("Submission", back_populates="test_results")
    testcase = relationship("TestCase", back_populates="results")
    
    # ================= Helper Properties =================
    @property
    def is_accepted(self) -> bool:
        """Check if this test case passed."""
        return self.status == SubmissionStatus.ACCEPTED
    
    @property
    def execution_time_ms(self) -> float:
        """Get execution time in milliseconds."""
        return self.execution_time or 0.0
    
    @property
    def memory_used_mb(self) -> float:
        """Get memory used in MB."""
        if self.memory_used:
            return self.memory_used / 1024
        return 0.0
    
    # ================= Helper Methods =================
    def mark_as_passed(self, execution_time: float = None, memory_used: int = None):
        """Mark test case as passed."""
        self.status = SubmissionStatus.ACCEPTED
        self.passed = True
        if execution_time:
            self.execution_time = execution_time
        if memory_used:
            self.memory_used = memory_used
    
    def mark_as_failed(self, status: SubmissionStatus, error_message: str = None):
        """Mark test case as failed."""
        self.status = status
        self.passed = False
        if error_message:
            self.error_message = error_message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert submission result to dictionary."""
        return {
            "id": self.id,
            "testcase_id": self.testcase_id,
            "status": self.status.value,
            "passed": self.passed,
            "execution_time_ms": self.execution_time_ms,
            "memory_used_kb": self.memory_used,
            "memory_used_mb": self.memory_used_mb,
            "error_message": self.error_message,
            "points_earned": self.points_earned,
            "judged_at": self.judged_at.isoformat() if self.judged_at else None,
        }
    
    def to_dict_with_output(self) -> Dict[str, Any]:
        """Convert to dictionary including actual/expected output."""
        data = self.to_dict()
        data["actual_output"] = self.actual_output
        data["expected_output"] = self.expected_output
        return data
    
    def __repr__(self):
        return (
            f"<SubmissionResult(submission_id={self.submission_id}, "
            f"testcase_id={self.testcase_id}, status='{self.status.value}', "
            f"passed={self.passed})>"
        )


print("=" * 60)
print("✅ SUBMISSION MODELS LOADED SUCCESSFULLY")
print(f"   Submission table: {Submission.__tablename__}")
print(f"   SubmissionResult table: {SubmissionResult.__tablename__}")
print(f"   Status types: {[s.value for s in SubmissionStatus]}")
print("=" * 60)