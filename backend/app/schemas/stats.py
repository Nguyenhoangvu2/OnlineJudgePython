# backend/app/schemas/stats.py

from pydantic import BaseModel, Field, ConfigDict
from datetime import date, datetime
from typing import Dict, List, Optional, Any
from enum import Enum


# ========== Enums ==========

class RiskLevelEnum(str, Enum):
    """Mức độ rủi ro đạo văn."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
    
    @property
    def display_name(self) -> str:
        names = {
            "none": "Không có rủi ro",
            "low": "Rủi ro thấp",
            "medium": "Rủi ro trung bình",
            "high": "Rủi ro cao",
            "very_high": "Rủi ro rất cao",
        }
        return names.get(self.value, self.value)


# ========== Dashboard Stats ==========

class DashboardStats(BaseModel):
    """Thống kê tổng quan cho dashboard."""
    total_users: int = Field(0, description="Tổng số người dùng")
    total_problems: int = Field(0, description="Tổng số bài tập")
    total_submissions: int = Field(0, description="Tổng số bài nộp")
    accepted_submissions: int = Field(0, description="Số bài được chấp nhận")
    active_users: int = Field(0, description="Người dùng hoạt động (7 ngày)")
    acceptance_rate: float = Field(0.0, description="Tỷ lệ chấp nhận (%)")
    problems_by_difficulty: Dict[str, int] = Field(default_factory=dict, description="Bài tập theo độ khó")
    
    # Plagiarism stats
    flagged_submissions: int = Field(0, description="Bài nộp bị flag đạo văn")
    high_risk_submissions: int = Field(0, description="Bài nộp rủi ro cao")
    average_plagiarism_score: float = Field(0.0, description="Điểm đạo văn trung bình")
    plagiarism_rate: float = Field(0.0, description="Tỷ lệ đạo văn (%)")
    top_plagiarism_students: List[Dict[str, Any]] = Field(default_factory=list, description="Top sinh viên vi phạm")
    
    model_config = ConfigDict(from_attributes=True)


# ========== User Stats ==========

class UserStats(BaseModel):
    """Thống kê của một người dùng."""
    username: str = Field(..., description="Tên đăng nhập")
    full_name: Optional[str] = Field(None, description="Họ và tên")
    total_submissions: int = Field(0, description="Tổng số bài nộp")
    accepted_submissions: int = Field(0, description="Số bài đúng")
    solved_problems: int = Field(0, description="Số bài đã giải")
    acceptance_rate: float = Field(0.0, description="Tỷ lệ đúng (%)")
    
    # Plagiarism stats
    plagiarism_flags: int = Field(0, description="Số bài bị flag đạo văn")
    average_plagiarism_score: float = Field(0.0, description="Điểm đạo văn trung bình")
    plagiarism_risk_level: str = Field("none", description="Mức độ rủi ro")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Problem Stats ==========

class ProblemStats(BaseModel):
    """Thống kê của một bài tập."""
    title: str = Field(..., description="Tên bài tập")
    difficulty: str = Field(..., description="Độ khó")
    total_submissions: int = Field(0, description="Tổng số bài nộp")
    accepted_submissions: int = Field(0, description="Số bài đúng")
    acceptance_rate: float = Field(0.0, description="Tỷ lệ đúng (%)")
    
    # Plagiarism stats
    plagiarized_submissions: int = Field(0, description="Số bài bị đạo văn")
    plagiarism_rate: float = Field(0.0, description="Tỷ lệ đạo văn (%)")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Daily Activity ==========

class DailyActivity(BaseModel):
    """Hoạt động theo ngày."""
    activity_date: date = Field(..., description="Ngày")
    submissions: int = Field(0, description="Số bài nộp")
    accepted: int = Field(0, description="Số bài đúng")
    
    # Optional: plagiarism trend
    plagiarized: Optional[int] = Field(0, description="Số bài bị đạo văn")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Submission Stats ==========

class SubmissionStats(BaseModel):
    """Thống kê bài nộp."""
    daily_stats: List[DailyActivity] = Field(default_factory=list, description="Thống kê theo ngày")
    
    # Plagiarism trend
    plagiarism_trend: Optional[List[Dict[str, Any]]] = Field(None, description="Xu hướng đạo văn")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Teacher Dashboard Stats ==========

class TeacherDashboardStats(BaseModel):
    """Dashboard dành cho giáo viên."""
    total_students: int = Field(0, description="Tổng số sinh viên")
    total_submissions: int = Field(0, description="Tổng số bài nộp")
    acceptance_rate: float = Field(0.0, description="Tỷ lệ đúng trung bình")
    
    # Plagiarism stats for class
    students_with_plagiarism: int = Field(0, description="Số sinh viên có đạo văn")
    total_plagiarism_flags: int = Field(0, description="Tổng số flag đạo văn")
    plagiarism_rate: float = Field(0.0, description="Tỷ lệ đạo văn (%)")
    
    # Top problematic problems
    top_plagiarism_problems: List[Dict[str, Any]] = Field(default_factory=list, description="Bài tập có đạo văn nhiều nhất")
    
    # Weekly trend
    weekly_plagiarism_trend: List[Dict[str, Any]] = Field(default_factory=list, description="Xu hướng đạo văn theo tuần")
    
    # Risk distribution
    risk_distribution: Dict[str, int] = Field(default_factory=dict, description="Phân bố mức độ rủi ro")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Plagiarism Report Stats ==========

class PlagiarismReportStats(BaseModel):
    """Thống kê báo cáo đạo văn."""
    total_reports: int = Field(0, description="Tổng số báo cáo")
    high_risk: int = Field(0, description="Rủi ro cao (>=70%)")
    medium_risk: int = Field(0, description="Rủi ro trung bình (50-70%)")
    low_risk: int = Field(0, description="Rủi ro thấp (30-50%)")
    very_low: int = Field(0, description="Rất thấp (<30%)")
    
    # Per problem
    reports_by_problem: Dict[str, int] = Field(default_factory=dict, description="Báo cáo theo bài tập")
    
    # Per student
    reports_by_student: Dict[str, int] = Field(default_factory=dict, description="Báo cáo theo sinh viên")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Plagiarism Comparison (PI 3.2) ==========

class MethodComparison(BaseModel):
    """So sánh giữa các phương pháp phát hiện đạo văn."""
    detections: int = Field(0, description="Số lượng phát hiện")
    unique_detections: int = Field(0, description="Phát hiện độc nhất")
    average_similarity: float = Field(0.0, description="Độ tương đồng trung bình")
    precision: float = Field(0.0, description="Độ chính xác (%)")
    description: str = Field("", description="Mô tả phương pháp")


class PlagiarismComparison(BaseModel):
    """Kết quả so sánh AST vs Text-based plagiarism detection."""
    problem_id: Optional[int] = Field(None, description="ID bài tập")
    method_comparison: Dict[str, MethodComparison] = Field(..., description="So sánh các phương pháp")
    both_methods_detected: int = Field(0, description="Cả hai phương pháp đều phát hiện")
    total_comparisons: int = Field(0, description="Tổng số cặp so sánh")
    conclusion: str = Field("", description="Kết luận")
    recommendation: str = Field("", description="Khuyến nghị")
    sample_size: int = Field(0, description="Kích thước mẫu")
    
    model_config = ConfigDict(from_attributes=True)


# ========== Plagiarism Report Detail ==========

class SuspiciousSubmission(BaseModel):
    """Bài nộp đáng ngờ."""
    submission_id: int
    user_id: int
    username: str
    similarity_score: float
    similarity_percentage: float
    status: str
    submitted_at: datetime


class RepeatOffender(BaseModel):
    """Sinh viên tái phạm."""
    user_id: int
    username: str
    submission_count: int
    max_similarity: float
    avg_similarity: float


class PlagiarismReportDetail(BaseModel):
    """Chi tiết báo cáo đạo văn cho một bài tập."""
    problem_id: int
    problem_title: str
    threshold: float
    total_submissions: int
    flagged_submissions: int
    flagged_percentage: float
    suspicious_submissions: List[SuspiciousSubmission]
    repeat_offenders: List[RepeatOffender]
    
    model_config = ConfigDict(from_attributes=True)


# ========== Activity Stats ==========

class ActivityStats(BaseModel):
    """Thống kê hoạt động."""
    date: date
    active_users: int
    new_users: int
    submissions: int
    accepted_submissions: int
    plagiarism_flags: int
    
    model_config = ConfigDict(from_attributes=True)


class SystemStats(BaseModel):
    """Thống kê hệ thống tổng hợp."""
    total_users: int
    total_problems: int
    total_submissions: int
    total_plagiarism_reports: int
    storage_used_mb: float
    api_requests_today: int
    average_response_time_ms: float
    
    model_config = ConfigDict(from_attributes=True)


# ========== Export all ==========

__all__ = [
    # Enums
    "RiskLevelEnum",
    
    # Dashboard
    "DashboardStats",
    "TeacherDashboardStats",
    "SystemStats",
    
    # User stats
    "UserStats",
    
    # Problem stats
    "ProblemStats",
    
    # Submission stats
    "DailyActivity",
    "SubmissionStats",
    "ActivityStats",
    
    # Plagiarism stats
    "PlagiarismReportStats",
    "PlagiarismReportDetail",
    "PlagiarismComparison",
    "MethodComparison",
    "SuspiciousSubmission",
    "RepeatOffender",
]


print("=" * 60)
print("✅ STATS SCHEMAS LOADED SUCCESSFULLY")
print(f"   Schemas: DashboardStats, TeacherDashboardStats, PlagiarismComparison, etc.")
print("=" * 60)