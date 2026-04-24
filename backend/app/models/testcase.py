# backend/app/models/testcase.py

from sqlalchemy import Column, Integer, Text, Float, Boolean, ForeignKey, String, Enum, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from typing import Optional, List, Dict, Any
import json
import enum

from app.core.database import Base


class OutputCheckerType(str, enum.Enum):
    """Types of output checking for test cases."""
    EXACT = "exact"                      # Exact string match
    IGNORE_WHITESPACE = "ignore_whitespace"  # Ignore spaces, tabs, newlines
    IGNORE_CASE = "ignore_case"          # Case-insensitive comparison
    IGNORE_WHITESPACE_CASE = "ignore_whitespace_case"  # Both
    SPECIAL_JUDGE = "special_judge"      # Custom checker function
    FLOATING_POINT = "floating_point"    # For floating point comparisons with tolerance
    
    @classmethod
    def values(cls) -> List[str]:
        """Get all output checker type values."""
        return [checker.value for checker in cls]


class TestCase(Base):
    """Test case model for problem evaluation."""
    
    __tablename__ = "testcases"
    
    # ================= Basic Info =================
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    problem_id = Column(
        Integer,
        ForeignKey("problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # ================= Test Data =================
    input_data = Column(Text, nullable=False)
    expected_output = Column(Text, nullable=False)
    
    # ================= Output Checking =================
    output_checker = Column(Enum(OutputCheckerType), default=OutputCheckerType.EXACT, nullable=False)
    tolerance = Column(Float, default=1e-6, nullable=True)  # For floating point comparisons
    
    # Special judge script (if output_checker == SPECIAL_JUDGE)
    special_judge_script = Column(Text, nullable=True)
    
    # ================= Scoring =================
    weight = Column(Float, default=1.0, nullable=False)
    is_sample = Column(Boolean, default=False, nullable=False, index=True)
    is_hidden = Column(Boolean, default=False, nullable=False, index=True)
    
    # ================= Performance Limits (override problem defaults) =================
    time_limit = Column(Float, nullable=True)   # seconds (None = use problem default)
    memory_limit = Column(Integer, nullable=True)  # MB (None = use problem default)
    
    # ================= Ordering =================
    sort_order = Column(Integer, default=0, nullable=False, index=True)
    
    # ================= Metadata =================
    description = Column(Text, nullable=True)  # Description of what this test case tests
    tags = Column(String(255), nullable=True)  # Comma-separated tags
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # ================= Relationships =================
    problem = relationship("Problem", back_populates="testcases")
    
    # TODO: Tạo model SubmissionResult sau
    results = relationship("SubmissionResult", back_populates="testcase", cascade="all, delete-orphan")
    
    # ================= Helper Properties =================
    @property
    def has_custom_checker(self) -> bool:
        """Check if test case uses custom output checker."""
        return self.output_checker != OutputCheckerType.EXACT
    
    @property
    def needs_special_judge(self) -> bool:
        """Check if test case needs special judge."""
        return self.output_checker == OutputCheckerType.SPECIAL_JUDGE
    
    @property
    def effective_time_limit(self) -> float:
        """Get effective time limit (test case override or problem default)."""
        if self.time_limit is not None:
            return self.time_limit
        if self.problem and self.problem.time_limit:
            return self.problem.time_limit
        return 1.0  # Default 1 second
    
    @property
    def effective_memory_limit(self) -> int:
        """Get effective memory limit (test case override or problem default)."""
        if self.memory_limit is not None:
            return self.memory_limit
        if self.problem and self.problem.memory_limit:
            return self.problem.memory_limit
        return 256  # Default 256 MB
    
    @property
    def tag_list(self) -> List[str]:
        """Get tags as list."""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
    
    # ================= Helper Methods =================
    def check_output(self, actual_output: str) -> bool:
        """
        Check if actual output matches expected output.
        
        Args:
            actual_output: The output from user's code
            
        Returns:
            True if output matches according to checker type
        """
        if not actual_output and not self.expected_output:
            return True
        
        if self.output_checker == OutputCheckerType.EXACT:
            return actual_output == self.expected_output
        
        elif self.output_checker == OutputCheckerType.IGNORE_WHITESPACE:
            return self._normalize_whitespace(actual_output) == self._normalize_whitespace(self.expected_output)
        
        elif self.output_checker == OutputCheckerType.IGNORE_CASE:
            return (actual_output or "").lower() == (self.expected_output or "").lower()
        
        elif self.output_checker == OutputCheckerType.IGNORE_WHITESPACE_CASE:
            return self._normalize_whitespace(actual_output).lower() == self._normalize_whitespace(self.expected_output).lower()
        
        elif self.output_checker == OutputCheckerType.FLOATING_POINT:
            return self._compare_floating_point(actual_output, self.expected_output)
        
        elif self.output_checker == OutputCheckerType.SPECIAL_JUDGE:
            return self._run_special_judge(actual_output)
        
        return False
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace for comparison."""
        if not text:
            return ""
        # Split by whitespace and join with single space
        return ' '.join(text.split())
    
    def _compare_floating_point(self, actual: str, expected: str) -> bool:
        """Compare floating point numbers with tolerance."""
        try:
            # Handle multiple numbers (e.g., "1.0 2.0 3.0")
            actual_parts = actual.strip().split()
            expected_parts = expected.strip().split()
            
            if len(actual_parts) != len(expected_parts):
                return False
            
            for a, e in zip(actual_parts, expected_parts):
                actual_val = float(a)
                expected_val = float(e)
                if abs(actual_val - expected_val) > (self.tolerance or 1e-6):
                    return False
            return True
        except (ValueError, TypeError, AttributeError):
            return False
    
    def _run_special_judge(self, actual_output: str) -> bool:
        """
        Run special judge script if provided.
        For now, returns True. In production, this would execute the script.
        """
        if self.special_judge_script:
            # TODO: Implement special judge execution
            # This would run the custom judge script
            pass
        return actual_output == self.expected_output
    
    def to_dict(self, include_expected_output: bool = False) -> Dict[str, Any]:
        """Convert test case to dictionary."""
        data = {
            "id": self.id,
            "problem_id": self.problem_id,
            "input": self.input_data,
            "is_sample": self.is_sample,
            "is_hidden": self.is_hidden,
            "weight": self.weight,
            "sort_order": self.sort_order,
            "output_checker": self.output_checker.value,
            "time_limit": self.effective_time_limit,
            "memory_limit": self.effective_memory_limit,
        }
        
        if include_expected_output:
            data["expected_output"] = self.expected_output
        
        if self.description:
            data["description"] = self.description
        
        if self.tags:
            data["tags"] = self.tag_list
        
        return data
    
    def to_sample_dict(self) -> Dict[str, Any]:
        """Convert to sample test case format (for API response)."""
        return {
            "input": self.input_data,
            "expected_output": self.expected_output,
            "description": self.description,
        }
    
    def to_admin_dict(self) -> Dict[str, Any]:
        """Convert to admin view (includes all fields)."""
        return {
            "id": self.id,
            "problem_id": self.problem_id,
            "input": self.input_data[:200] + "..." if len(self.input_data) > 200 else self.input_data,
            "expected_output": self.expected_output[:200] + "..." if len(self.expected_output) > 200 else self.expected_output,
            "is_sample": self.is_sample,
            "is_hidden": self.is_hidden,
            "weight": self.weight,
            "output_checker": self.output_checker.value,
            "time_limit": self.time_limit,
            "memory_limit": self.memory_limit,
            "sort_order": self.sort_order,
            "description": self.description,
            "tags": self.tag_list,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def __repr__(self):
        return (
            f"<TestCase(id={self.id}, problem_id={self.problem_id}, "
            f"is_sample={self.is_sample}, weight={self.weight})>"
        )
    
    def __str__(self):
        preview_input = self.input_data[:50] + "..." if len(self.input_data) > 50 else self.input_data
        return f"Test case {self.id}: {preview_input}"


print("=" * 60)
print("✅ TESTCASE MODEL LOADED SUCCESSFULLY")
print(f"   Table: {TestCase.__tablename__}")
print(f"   Checker types: {[c.value for c in OutputCheckerType]}")
print("=" * 60)