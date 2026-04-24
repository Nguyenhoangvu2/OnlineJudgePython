# backend/app/schemas/problem.py

from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ========== Enums ==========

class ProblemDifficultyEnum(str, Enum):
    """Độ khó bài tập."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    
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


# ========== TestCase Schemas ==========

class TestCaseSchema(BaseModel):
    input_data: str = Field(..., description="Dữ liệu đầu vào")
    expected_output: str = Field(..., description="Đầu ra mong đợi")
    is_sample: bool = Field(False, description="Là test case mẫu?")
    weight: float = Field(1.0, ge=0.1, le=10.0, description="Trọng số điểm")
    description: Optional[str] = Field(None, description="Mô tả test case")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "input_data": "1 2\n",
                "expected_output": "3\n",
                "is_sample": True,
                "weight": 1.0,
                "description": "Test cộng hai số"
            }
        }
    )


class TestCaseResponse(BaseModel):
    id: int
    problem_id: int
    input_data: str
    expected_output: str
    is_sample: bool
    is_hidden: bool = False
    weight: float
    sort_order: int = 0
    description: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class TestCaseListResponse(BaseModel):
    items: List[TestCaseResponse]
    total: int
    sample_count: int
    hidden_count: int


class SampleTestCaseResponse(BaseModel):
    input: str = Field(..., description="Dữ liệu đầu vào mẫu")
    output: str = Field(..., description="Đầu ra mong đợi mẫu")
    description: Optional[str] = Field(None, description="Giải thích")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Request Schemas ==========

class ProblemCreate(BaseModel):
    """Tạo bài tập mới."""
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(...)
    input_description: Optional[str] = None
    output_description: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    explanation: Optional[str] = None
    constraints: Optional[str] = None
    
    # ✅ SỬA: memory_limit default 128MB (theo đề cương)
    time_limit: float = Field(1.0, ge=0.1, le=10.0, description="Giới hạn thời gian (giây)")
    memory_limit: int = Field(128, ge=64, le=512, description="Giới hạn bộ nhớ (MB)")
    
    # ✅ THÊM: cpu_limit (theo đề cương)
    cpu_limit: float = Field(0.5, ge=0.1, le=2.0, description="Giới hạn CPU (cores)")
    
    difficulty: str = Field("easy", description="Độ khó: easy, medium, hard")
    tags: Optional[str] = Field(None, description="Tags (cách nhau bằng dấu phẩy)")
    
    default_score: int = Field(100, ge=1, le=100)
    is_public: bool = Field(True)
    
    testcases: List[TestCaseSchema] = Field(..., min_length=1)
    
    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        allowed = ["easy", "medium", "hard"]
        if v.lower() not in allowed:
            raise ValueError(f"Difficulty must be one of {allowed}")
        return v.lower()
    
    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: Optional[str]) -> Optional[str]:
        if v:
            tags = [tag.strip() for tag in v.split(",")]
            if len(tags) > 10:
                raise ValueError("Maximum 10 tags allowed")
            return ",".join(tags)
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Two Sum",
                "description": "Given an array of integers...",
                "time_limit": 1.0,
                "memory_limit": 128,
                "cpu_limit": 0.5,
                "difficulty": "easy",
                "tags": "array,hash-table",
                "is_public": True,
                "testcases": [...]
            }
        }
    )


class ProblemUpdate(BaseModel):
    """Cập nhật bài tập."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    input_description: Optional[str] = None
    output_description: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    explanation: Optional[str] = None
    constraints: Optional[str] = None
    
    time_limit: Optional[float] = Field(None, ge=0.1, le=10.0)
    memory_limit: Optional[int] = Field(None, ge=64, le=512)
    cpu_limit: Optional[float] = Field(None, ge=0.1, le=2.0)  # ✅ THÊM
    
    difficulty: Optional[str] = None
    tags: Optional[str] = None
    
    default_score: Optional[int] = Field(None, ge=1, le=100)
    is_public: Optional[bool] = None
    
    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: Optional[str]) -> Optional[str]:
        if v:
            allowed = ["easy", "medium", "hard"]
            if v.lower() not in allowed:
                raise ValueError(f"Difficulty must be one of {allowed}")
            return v.lower()
        return v


class ProblemFilter(BaseModel):
    difficulty: Optional[str] = None
    search: Optional[str] = None
    tags: Optional[str] = None
    is_public: Optional[bool] = None
    min_acceptance_rate: Optional[float] = Field(None, ge=0, le=100)
    sort_by: Optional[str] = Field("created_at")
    sort_order: Optional[str] = Field("desc")


# ========== Response Schemas ==========

class ProblemResponse(BaseModel):
    """Chi tiết bài tập."""
    id: int
    title: str
    description: str
    input_description: Optional[str] = None
    output_description: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    explanation: Optional[str] = None
    constraints: Optional[str] = None
    
    time_limit: float
    memory_limit: int
    cpu_limit: float  # ✅ THÊM
    
    difficulty: str
    difficulty_display: Optional[str] = None
    difficulty_icon: Optional[str] = None
    tags: Optional[str] = None
    tags_list: Optional[List[str]] = None
    
    total_submissions: int = 0
    accepted_submissions: int = 0
    acceptance_rate: float = 0.0
    solved_count: int = 0
    
    default_score: int = 100
    is_public: bool = True
    is_featured: bool = False
    
    created_by: int
    creator_name: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    sample_testcases: List[SampleTestCaseResponse] = []
    
    plagiarism_rate: Optional[float] = None
    plagiarism_warning: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        if self.difficulty:
            try:
                diff_enum = ProblemDifficultyEnum(self.difficulty)
                self.difficulty_display = diff_enum.display_name
                self.difficulty_icon = diff_enum.icon
            except ValueError:
                pass
        
        if self.tags:
            self.tags_list = [tag.strip() for tag in self.tags.split(",") if tag.strip()]


class ProblemListResponse(BaseModel):
    id: int
    title: str
    difficulty: str
    difficulty_display: Optional[str] = None
    difficulty_icon: Optional[str] = None
    total_submissions: int = 0
    acceptance_rate: float = 0.0
    created_at: datetime
    tags_list: Optional[List[str]] = None
    solved: Optional[bool] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        if self.difficulty:
            try:
                diff_enum = ProblemDifficultyEnum(self.difficulty)
                self.difficulty_display = diff_enum.display_name
                self.difficulty_icon = diff_enum.icon
            except ValueError:
                pass


class ProblemDetailResponse(ProblemResponse):
    user_solved: Optional[bool] = None
    user_last_submission_status: Optional[str] = None
    user_best_score: Optional[float] = None


class ProblemAdminResponse(ProblemResponse):
    testcases: List[TestCaseResponse] = []
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None


class ProblemStatsResponse(BaseModel):
    problem_id: int
    problem_title: str
    total_submissions: int
    accepted_submissions: int
    acceptance_rate: float
    plagiarized_submissions: int
    plagiarism_rate: float
    status_breakdown: Dict[str, int] = Field(default_factory=dict)
    average_execution_time: Optional[float] = None
    average_memory_used: Optional[float] = None
    best_execution_time: Optional[float] = None
    best_memory_used: Optional[float] = None
    submissions_by_difficulty: Optional[Dict[str, int]] = None
    
    model_config = ConfigDict(from_attributes=True)


class ProblemWithPagination(BaseModel):
    items: List[ProblemListResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    
    model_config = ConfigDict(from_attributes=True)


# ========== Bulk Operations ==========

class BulkTestCaseCreate(BaseModel):
    testcases: List[TestCaseSchema] = Field(..., min_length=1, max_length=100)
    replace_existing: bool = Field(False)


class BulkTestCaseResponse(BaseModel):
    message: str
    problem_id: int
    testcases_added: int
    testcases_removed: Optional[int] = None


# ========== Export all ==========

__all__ = [
    "ProblemDifficultyEnum",
    "TestCaseSchema",
    "TestCaseResponse",
    "TestCaseListResponse",
    "SampleTestCaseResponse",
    "ProblemCreate",
    "ProblemUpdate",
    "ProblemFilter",
    "BulkTestCaseCreate",
    "ProblemResponse",
    "ProblemListResponse",
    "ProblemDetailResponse",
    "ProblemAdminResponse",
    "ProblemStatsResponse",
    "ProblemWithPagination",
    "BulkTestCaseResponse",
]


print("=" * 60)
print("✅ PROBLEM SCHEMAS LOADED SUCCESSFULLY")
print(f"   Resource limits: time_limit, memory_limit={ProblemCreate.model_fields['memory_limit'].default}MB, cpu_limit={ProblemCreate.model_fields['cpu_limit'].default} cores")
print("=" * 60)