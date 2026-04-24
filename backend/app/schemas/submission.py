# backend/app/schemas/submission.py

from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ========== Enums ==========

class SubmissionStatusEnum(str, Enum):
    """Trạng thái bài nộp."""
    PENDING = "pending"
    JUDGING = "judging"
    ACCEPTED = "accepted"
    WRONG_ANSWER = "wrong_answer"
    TIME_LIMIT_EXCEEDED = "time_limit_exceeded"
    MEMORY_LIMIT_EXCEEDED = "memory_limit_exceeded"
    RUNTIME_ERROR = "runtime_error"
    COMPILATION_ERROR = "compilation_error"
    INTERNAL_ERROR = "internal_error"
    
    @property
    def display_name(self) -> str:
        """Get Vietnamese display name."""
        names = {
            "pending": "Đang chờ",
            "judging": "Đang chấm",
            "accepted": "Chấp nhận",
            "wrong_answer": "Sai kết quả",
            "time_limit_exceeded": "Quá thời gian",
            "memory_limit_exceeded": "Quá bộ nhớ",
            "runtime_error": "Lỗi thực thi",
            "compilation_error": "Lỗi biên dịch",
            "internal_error": "Lỗi hệ thống",
        }
        return names.get(self.value, self.value)
    
    @property
    def is_final(self) -> bool:
        """Check if status is final."""
        return self not in [SubmissionStatusEnum.PENDING, SubmissionStatusEnum.JUDGING]
    
    @property
    def is_success(self) -> bool:
        """Check if status is success."""
        return self == SubmissionStatusEnum.ACCEPTED
    
    @property
    def color(self) -> str:
        """Get color for UI."""
        colors = {
            "pending": "secondary",
            "judging": "info",
            "accepted": "success",
            "wrong_answer": "danger",
            "time_limit_exceeded": "warning",
            "memory_limit_exceeded": "warning",
            "runtime_error": "danger",
            "compilation_error": "danger",
            "internal_error": "dark",
        }
        return colors.get(self.value, "secondary")


# ========== Request Schemas ==========

class SubmissionCreate(BaseModel):
    """Nộp bài mới."""
    problem_id: int = Field(..., description="ID bài tập", gt=0)
    code: str = Field(..., description="Mã nguồn Python", min_length=1)
    language: str = Field("python", description="Ngôn ngữ lập trình")
    
    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        """Validate code content."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Code cannot be empty")
        if len(v) > 1024 * 100:  # 100KB limit
            raise ValueError("Code too large (max 100KB)")
        return v
    
    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        """Validate language."""
        allowed = ["python", "python3", "pypy", "pypy3"]
        if v not in allowed:
            raise ValueError(f"Language must be one of {allowed}")
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "problem_id": 1,
                "code": "def solve():\n    return 'Hello'\n\nprint(solve())",
                "language": "python"
            }
        }
    )


class SubmissionFilter(BaseModel):
    """Bộ lọc cho danh sách bài nộp."""
    problem_id: Optional[int] = Field(None, description="Filter by problem ID", gt=0)
    user_id: Optional[int] = Field(None, description="Filter by user ID", gt=0)
    status: Optional[SubmissionStatusEnum] = Field(None, description="Filter by status")
    min_score: Optional[float] = Field(None, description="Minimum score", ge=0, le=100)
    max_score: Optional[float] = Field(None, description="Maximum score", ge=0, le=100)
    from_date: Optional[datetime] = Field(None, description="Submissions after this date")
    to_date: Optional[datetime] = Field(None, description="Submissions before this date")
    plagiarism_flagged: Optional[bool] = Field(None, description="Filter flagged submissions")
    
    @model_validator(mode="after")
    def validate_dates(self) -> "SubmissionFilter":
        """Validate date range."""
        if self.to_date and self.from_date and self.to_date < self.from_date:
            raise ValueError("to_date must be after from_date")
        return self


class RejudgeRequest(BaseModel):
    """Yêu cầu chấm lại."""
    submission_ids: Optional[List[int]] = Field(None, description="Specific submission IDs")
    problem_id: Optional[int] = Field(None, description="Rejudge all submissions for problem")
    user_id: Optional[int] = Field(None, description="Rejudge all submissions for user")
    
    @field_validator("submission_ids")
    @classmethod
    def validate_ids(cls, v):
        """Validate submission IDs."""
        if v and len(v) > 1000:
            raise ValueError("Cannot rejudge more than 1000 submissions at once")
        return v
    
    @model_validator(mode="after")
    def validate_filters(self) -> "RejudgeRequest":
        """Validate that at least one filter is provided."""
        if not self.submission_ids and not self.problem_id and not self.user_id:
            raise ValueError("Must provide submission_ids, problem_id, or user_id")
        return self


# ========== Response Schemas ==========

class SubmissionResultResponse(BaseModel):
    """Kết quả của một test case."""
    testcase_id: int = Field(..., description="Test case ID")
    testcase_order: Optional[int] = Field(None, description="Order of test case")
    status: SubmissionStatusEnum = Field(..., description="Status")
    passed: bool = Field(False, description="Whether test case passed")
    actual_output: Optional[str] = Field(None, description="Actual output")
    expected_output: Optional[str] = Field(None, description="Expected output")
    execution_time: Optional[float] = Field(None, description="Execution time in ms")
    memory_used: Optional[int] = Field(None, description="Memory used in KB")
    error_message: Optional[str] = Field(None, description="Error message if any")
    points_earned: Optional[float] = Field(0, description="Points earned")
    
    model_config = ConfigDict(from_attributes=True)


class SubmissionResponse(BaseModel):
    """Chi tiết bài nộp."""
    id: int = Field(..., description="Submission ID")
    user_id: int = Field(..., description="User ID")
    username: Optional[str] = Field(None, description="Username")
    problem_id: int = Field(..., description="Problem ID")
    problem_title: Optional[str] = Field(None, description="Problem title")
    
    code: str = Field(..., description="Source code")
    language: str = Field(..., description="Programming language")
    code_length: Optional[int] = Field(None, description="Code length in characters")
    
    status: SubmissionStatusEnum = Field(..., description="Submission status")
    score: float = Field(..., description="Score (0-100)")
    
    execution_time: Optional[float] = Field(None, description="Total execution time in ms")
    memory_used: Optional[int] = Field(None, description="Peak memory usage in KB")
    error_message: Optional[str] = Field(None, description="Error message if any")
    
    passed_testcases: int = Field(0, description="Number of passed test cases")
    total_testcases: int = Field(0, description="Total test cases")
    
    # Plagiarism info
    plagiarism_score: Optional[float] = Field(None, description="Plagiarism similarity score")
    plagiarism_risk: Optional[str] = Field(None, description="Plagiarism risk level")
    
    # Timestamps
    submitted_at: datetime = Field(..., description="Submission time")
    judged_at: Optional[datetime] = Field(None, description="Judging completion time")
    
    # Detailed results (optional)
    test_results: Optional[List[SubmissionResultResponse]] = Field(None, description="Detailed test results")
    
    model_config = ConfigDict(from_attributes=True)
    
    @property
    def acceptance_rate(self) -> float:
        """Calculate acceptance rate."""
        if self.total_testcases == 0:
            return 0.0
        return (self.passed_testcases / self.total_testcases) * 100


class SubmissionListResponse(BaseModel):
    """Danh sách bài nộp (tóm tắt)."""
    id: int = Field(..., description="Submission ID")
    problem_id: int = Field(..., description="Problem ID")
    problem_title: str = Field(..., description="Problem title")
    status: SubmissionStatusEnum = Field(..., description="Submission status")
    score: float = Field(..., description="Score (0-100)")
    execution_time: Optional[float] = Field(None, description="Execution time in ms")
    memory_used: Optional[int] = Field(None, description="Memory used in KB")
    submitted_at: datetime = Field(..., description="Submission time")
    
    # Plagiarism indicator
    has_plagiarism: Optional[bool] = Field(None, description="Whether flagged for plagiarism")
    
    model_config = ConfigDict(from_attributes=True)


class SubmissionDetailResponse(SubmissionResponse):
    """Extended submission response with additional details."""
    user_email: Optional[str] = Field(None, description="User email")
    user_full_name: Optional[str] = Field(None, description="User full name")
    stderr: Optional[str] = Field(None, description="Standard error output")
    compiler_output: Optional[str] = Field(None, description="Compiler output")
    retry_count: Optional[int] = Field(0, description="Number of retries")
    judged_by_worker: Optional[str] = Field(None, description="Worker that processed")
    plagiarism_warning: Optional[str] = Field(None, description="Plagiarism warning message")


class JudgeResult(BaseModel):
    """Kết quả chấm bài từ worker."""
    submission_id: int = Field(..., description="Submission ID")
    status: SubmissionStatusEnum = Field(..., description="Final status")
    score: float = Field(..., description="Score (0-100)")
    execution_time: float = Field(0, description="Total execution time in ms")
    memory_used: int = Field(0, description="Peak memory usage in KB")
    passed_testcases: int = Field(0, description="Number of passed test cases")
    total_testcases: int = Field(0, description="Total test cases")
    error_message: Optional[str] = Field(None, description="Error message if any")
    stderr: Optional[str] = Field(None, description="Standard error output")
    test_results: List[Dict[str, Any]] = Field(default_factory=list, description="Detailed test results")
    judged_at: datetime = Field(default_factory=_utc_now, description="Judging time")
    
    model_config = ConfigDict(from_attributes=True)


class SubmissionStatsResponse(BaseModel):
    """Thống kê bài nộp của user."""
    total_submissions: int = Field(0, description="Total submissions")
    accepted_submissions: int = Field(0, description="Accepted submissions")
    wrong_answer_count: int = Field(0, description="Wrong answer count")
    tle_count: int = Field(0, description="Time limit exceeded count")
    mle_count: int = Field(0, description="Memory limit exceeded count")
    rte_count: int = Field(0, description="Runtime error count")
    ce_count: int = Field(0, description="Compilation error count")
    acceptance_rate: float = Field(0.0, description="Acceptance rate (%)")
    average_execution_time: float = Field(0.0, description="Average execution time in ms")
    average_memory_used: float = Field(0.0, description="Average memory used in KB")
    
    # Plagiarism stats
    plagiarism_flagged: int = Field(0, description="Submissions flagged for plagiarism")
    average_plagiarism_score: float = Field(0.0, description="Average plagiarism score")
    
    # Daily breakdown
    submissions_by_day: List[Dict[str, Any]] = Field(default_factory=list, description="Submissions per day")
    status_breakdown: Dict[str, int] = Field(default_factory=dict, description="Breakdown by status")


class SubmissionQueueStatus(BaseModel):
    """Trạng thái hàng đợi bài nộp."""
    queue_length: int = Field(0, description="Number of submissions in queue")
    pending_submissions: int = Field(0, description="Pending submissions")
    judging_submissions: int = Field(0, description="Currently judging")
    workers_available: int = Field(0, description="Available workers")
    estimated_wait_time_seconds: int = Field(0, description="Estimated wait time")


class RejudgeResponse(BaseModel):
    """Kết quả chấm lại."""
    message: str = Field(..., description="Response message")
    submission_id: Optional[int] = Field(None, description="Submission ID if single")
    task_id: Optional[str] = Field(None, description="Celery task ID")
    total_submissions: Optional[int] = Field(None, description="Total submissions to rejudge")
    task_ids: Optional[List[str]] = Field(None, description="List of task IDs for batch")


# ========== WebSocket Messages ==========

class SubmissionStatusMessage(BaseModel):
    """WebSocket message for submission status update."""
    type: str = Field("submission_status", description="Message type")
    submission_id: int = Field(..., description="Submission ID")
    status: SubmissionStatusEnum = Field(..., description="New status")
    progress: Optional[float] = Field(None, description="Progress percentage (0-100)")
    message: Optional[str] = Field(None, description="Status message")
    timestamp: datetime = Field(default_factory=_utc_now, description="Message timestamp")


class JudgeProgressMessage(BaseModel):
    """WebSocket message for judging progress."""
    type: str = Field("judge_progress", description="Message type")
    submission_id: int = Field(..., description="Submission ID")
    current_test: int = Field(..., description="Current test case")
    total_tests: int = Field(..., description="Total test cases")
    progress_percent: float = Field(..., description="Progress percentage")
    message: str = Field(..., description="Progress message")
    timestamp: datetime = Field(default_factory=_utc_now, description="Message timestamp")


print("=" * 60)
print("✅ SUBMISSION SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: SubmissionCreate, SubmissionResponse, JudgeResult, etc.")
print("=" * 60)