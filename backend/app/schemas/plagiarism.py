# backend/app/schemas/plagiarism.py

from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ========== Enums ==========

class PlagiarismLevelEnum(str, Enum):
    """Mức độ đạo văn."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
    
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
    def risk_level(self) -> str:
        """Get risk level (critical/high/medium/low/none)."""
        risk_map = {
            "very_high": "critical",
            "high": "high",
            "medium": "medium",
            "low": "low",
            "none": "none",
        }
        return risk_map.get(self.value, "none")
    
    @classmethod
    def from_score(cls, score: float) -> "PlagiarismLevelEnum":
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


# ========== Request Schemas ==========

class PlagiarismCheckRequest(BaseModel):
    """Yêu cầu kiểm tra đạo văn."""
    problem_id: int = Field(..., description="ID bài tập", gt=0)
    submission_ids: Optional[List[int]] = Field(None, description="Danh sách bài nộp cần kiểm tra (nếu None thì kiểm tra tất cả)")
    threshold: float = Field(0.7, ge=0.0, le=1.0, description="Ngưỡng phát hiện đạo văn")
    
    @field_validator("threshold")
    @classmethod
    def validate_threshold(cls, v: float) -> float:
        """Validate threshold range."""
        if v < 0 or v > 1:
            raise ValueError("Threshold must be between 0 and 1")
        return v
    
    @field_validator("submission_ids")
    @classmethod
    def validate_submission_ids(cls, v: Optional[List[int]]) -> Optional[List[int]]:
        """Validate submission IDs."""
        if v and len(v) > 1000:
            raise ValueError("Cannot check more than 1000 submissions at once")
        if v:
            unique_ids = list(set(v))
            if len(unique_ids) != len(v):
                raise ValueError("Duplicate submission IDs found")
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "problem_id": 1,
                "submission_ids": [101, 102, 103],
                "threshold": 0.7
            }
        }
    )


class PlagiarismScanRequest(BaseModel):
    """Yêu cầu quét đạo văn định kỳ."""
    problem_id: Optional[int] = Field(None, description="ID bài tập (nếu None thì quét tất cả)", gt=0)
    auto_scan: bool = Field(True, description="Tự động quét?")
    threshold: float = Field(0.7, ge=0.0, le=1.0, description="Ngưỡng phát hiện")


class PlagiarismFilter(BaseModel):
    """Bộ lọc cho báo cáo đạo văn."""
    problem_id: Optional[int] = None
    min_similarity: Optional[float] = Field(None, ge=0, le=1)
    max_similarity: Optional[float] = Field(None, ge=0, le=1)
    level: Optional[PlagiarismLevelEnum] = None
    is_reviewed: Optional[bool] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None
    
    @model_validator(mode="after")
    def validate_date_range(self) -> "PlagiarismFilter":
        """Validate date range."""
        if self.from_date and self.to_date and self.to_date < self.from_date:
            raise ValueError("to_date must be after from_date")
        return self


# ========== Response Schemas ==========

class SubmissionInfo(BaseModel):
    """Thông tin tóm tắt bài nộp."""
    id: int
    username: str
    full_name: Optional[str] = None
    student_id: Optional[str] = None
    class_name: Optional[str] = None
    submitted_at: datetime
    score: float
    status: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class MatchedNodeInfo(BaseModel):
    """Thông tin node AST trùng khớp."""
    node_type: str = Field(..., description="Loại node (FunctionDef, Call, etc.)")
    line_start: int = Field(..., description="Dòng bắt đầu")
    line_end: int = Field(..., description="Dòng kết thúc")
    similarity: float = Field(..., description="Độ tương đồng của node")
    code_snippet_1: Optional[str] = Field(None, description="Đoạn code từ submission 1")
    code_snippet_2: Optional[str] = Field(None, description="Đoạn code từ submission 2")
    
    model_config = ConfigDict(from_attributes=True)


class PlagiarismReportResponse(BaseModel):
    """Báo cáo đạo văn chi tiết."""
    id: int
    problem_id: int
    problem_title: Optional[str] = None
    
    submission_id_1: int
    submission_1: Optional[SubmissionInfo] = None
    
    submission_id_2: int
    submission_2: Optional[SubmissionInfo] = None
    
    similarity_score: float
    similarity_percentage: float
    structure_similarity: Optional[float] = None
    token_similarity: Optional[float] = None
    text_similarity: Optional[float] = None
    
    level: PlagiarismLevelEnum
    level_display: Optional[str] = None
    level_color: Optional[str] = None
    risk_level: Optional[str] = None
    
    matched_nodes: Optional[List[MatchedNodeInfo]] = None
    report_data: Optional[Dict[str, Any]] = None
    
    is_reviewed: bool = False
    reviewer_id: Optional[int] = None
    reviewer_notes: Optional[str] = None
    action_taken: Optional[str] = None
    
    detected_at: datetime
    reviewed_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        """Post-initialization processing."""
        self.level_display = self.level.display_name
        self.level_color = self.level.color
        self.risk_level = self.level.risk_level


class PlagiarismPairResponse(BaseModel):
    """Cặp bài nộp có đạo văn (dùng cho hiển thị trên frontend)."""
    submission_1: SubmissionInfo
    submission_2: SubmissionInfo
    similarity: float
    similarity_percentage: float
    level: PlagiarismLevelEnum
    level_display: Optional[str] = None
    level_color: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
    
    def model_post_init(self, __context: Any = None) -> None:
        """Post-initialization processing."""
        self.level_display = self.level.display_name
        self.level_color = self.level.color


class PlagiarismSummaryResponse(BaseModel):
    """Tổng hợp báo cáo đạo văn cho một bài tập."""
    problem_id: int
    problem_title: str
    total_submissions: int = 0
    total_pairs_checked: int = 0
    
    high_risk_count: int = 0  # similarity > 70%
    medium_risk_count: int = 0  # similarity 50-70%
    low_risk_count: int = 0  # similarity 30-50%
    very_low_count: int = 0  # similarity < 30%
    
    reports: List[PlagiarismReportResponse] = []
    
    @property
    def plagiarism_rate(self) -> float:
        """Tỷ lệ bài có đạo văn (high + medium)."""
        flagged = self.high_risk_count + self.medium_risk_count
        if self.total_submissions == 0:
            return 0.0
        return round(flagged / self.total_submissions * 100, 2)
    
    @property
    def total_flagged(self) -> int:
        """Total flagged submissions."""
        return self.high_risk_count + self.medium_risk_count + self.low_risk_count
    
    model_config = ConfigDict(from_attributes=True)


class PlagiarismStatsResponse(BaseModel):
    """Thống kê đạo văn tổng thể."""
    total_problems_scanned: int = 0
    total_plagiarism_cases: int = 0
    total_submissions_checked: int = 0
    
    high_risk_cases: int = 0
    medium_risk_cases: int = 0
    low_risk_cases: int = 0
    
    average_similarity: float = 0.0
    max_similarity: float = 0.0
    
    top_plagiarized_problems: List[Dict[str, Any]] = []
    top_plagiarized_students: List[Dict[str, Any]] = []
    recent_reports: List[PlagiarismReportResponse] = []
    
    model_config = ConfigDict(from_attributes=True)


# ========== PI 3.2: AST vs Text-based Comparison ==========

class MethodComparisonDetail(BaseModel):
    """Chi tiết so sánh cho một phương pháp."""
    detections: int = Field(0, description="Số lượng phát hiện")
    unique_detections: int = Field(0, description="Phát hiện độc nhất (chỉ phương pháp này phát hiện)")
    average_similarity: float = Field(0.0, description="Độ tương đồng trung bình")
    precision: float = Field(0.0, description="Độ chính xác (%)")
    recall: float = Field(0.0, description="Độ phủ (%)")
    f1_score: float = Field(0.0, description="F1 Score")
    description: str = Field("", description="Mô tả phương pháp")
    advantages: List[str] = Field(default_factory=list, description="Ưu điểm")
    disadvantages: List[str] = Field(default_factory=list, description="Nhược điểm")


class PlagiarismComparisonResponse(BaseModel):
    """Kết quả so sánh AST vs Text-based plagiarism detection (PI 3.2)."""
    problem_id: Optional[int] = None
    problem_title: Optional[str] = None
    
    ast_method: MethodComparisonDetail = Field(..., description="Kết quả phương pháp AST")
    text_method: MethodComparisonDetail = Field(..., description="Kết quả phương pháp Text-based")
    
    both_methods_detected: int = Field(0, description="Cả hai phương pháp đều phát hiện")
    total_comparisons: int = Field(0, description="Tổng số cặp so sánh")
    
    ast_better_count: int = Field(0, description="Số cặp AST phát hiện tốt hơn")
    text_better_count: int = Field(0, description="Số cặp Text phát hiện tốt hơn")
    
    conclusion: str = Field("", description="Kết luận")
    recommendation: str = Field("", description="Khuyến nghị")
    sample_size: int = Field(0, description="Kích thước mẫu")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Teacher Dashboard ==========

class TeacherPlagiarismDashboard(BaseModel):
    """Dashboard đạo văn cho giáo viên."""
    class_summary: Dict[str, Any] = Field(default_factory=dict)
    problem_ranking: List[Dict[str, Any]] = Field(default_factory=list)
    student_ranking: List[Dict[str, Any]] = Field(default_factory=list)
    weekly_trend: List[Dict[str, Any]] = Field(default_factory=list)
    risk_distribution: Dict[str, int] = Field(default_factory=dict)
    recommendations: List[str] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


# ========== Aliases for backward compatibility ==========
PlagiarismReport = PlagiarismReportResponse
PlagiarismComparison = PlagiarismComparisonResponse


# ========== Export all ==========

__all__ = [
    # Enums
    "PlagiarismLevelEnum",
    
    # Request schemas
    "PlagiarismCheckRequest",
    "PlagiarismScanRequest",
    "PlagiarismFilter",
    
    # Response schemas
    "SubmissionInfo",
    "MatchedNodeInfo",
    "PlagiarismReportResponse",
    "PlagiarismPairResponse",
    "PlagiarismSummaryResponse",
    "PlagiarismStatsResponse",
    
    # PI 3.2 - Comparison
    "MethodComparisonDetail",
    "PlagiarismComparisonResponse",
    
    # Teacher dashboard
    "TeacherPlagiarismDashboard",
    
    # Aliases
    "PlagiarismReport",
    "PlagiarismComparison",
]


print("=" * 60)
print("✅ PLAGIARISM SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: PlagiarismCheckRequest, PlagiarismReportResponse, PlagiarismComparisonResponse, etc.")
print("=" * 60)