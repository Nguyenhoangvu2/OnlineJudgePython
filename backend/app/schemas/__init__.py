# backend/app/schemas/__init__.py

"""
Pydantic schemas for API request/response validation.

This package contains all Pydantic models used for:
- Request validation (Create, Update, Filter)
- Response serialization
- Data transformation between API and database models
"""

from typing import Any, List, Optional

# ================= Auth Schemas =================
from app.schemas.auth import (
    # Request
    UserCreate,
    UserLogin,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    RefreshTokenRequest,
    EmailVerificationRequest,
    ResendVerificationRequest,
    UserUpdate,  # ✅ THÊM DÒNG NÀY

    # Response
    UserResponse,
    UserDetailResponse,
    Token,
    TokenData,
    MessageResponse,
    ErrorResponse,
    ValidationErrorResponse,
    # Admin
    UserRoleUpdate,
    UserStatusUpdate,
    # Enums
    TokenType,
)

# ================= Problem Schemas =================
from app.schemas.problem import (
    # Enums
    ProblemDifficultyEnum,
    # TestCase
    TestCaseSchema,
    TestCaseResponse,
    TestCaseListResponse,
    SampleTestCaseResponse,
    # Request
    ProblemCreate,
    ProblemUpdate,
    ProblemFilter,
    BulkTestCaseCreate,
    # Response
    ProblemResponse,
    ProblemListResponse,
    ProblemDetailResponse,
    ProblemAdminResponse,
    ProblemStatsResponse,
    ProblemWithPagination,
    # Bulk response
    BulkTestCaseResponse,
)

# ================= Submission Schemas =================
from app.schemas.submission import (
    # Enums
    SubmissionStatusEnum,
    # Request
    SubmissionCreate,
    SubmissionFilter,
    RejudgeRequest,
    # Response
    SubmissionResponse,
    SubmissionListResponse,
    SubmissionDetailResponse,
    SubmissionResultResponse,
    SubmissionStatsResponse,
    JudgeResult,
    RejudgeResponse,
    SubmissionQueueStatus,
    # WebSocket
    SubmissionStatusMessage,
    JudgeProgressMessage,
)

# ================= Plagiarism Schemas =================
from app.schemas.plagiarism import (
    # Enums
    PlagiarismLevelEnum,
    # Request
    PlagiarismCheckRequest,
    PlagiarismScanRequest,
    PlagiarismFilter,
    # Response
    SubmissionInfo,
    MatchedNodeInfo,
    PlagiarismReportResponse,
    PlagiarismPairResponse,
    PlagiarismSummaryResponse,
    PlagiarismStatsResponse,
    # PI 3.2 - Comparison
    MethodComparisonDetail,
    PlagiarismComparisonResponse,
    # Teacher dashboard
    TeacherPlagiarismDashboard,
    # Aliases
    PlagiarismReport,
    PlagiarismComparison,
)

# ================= Stats Schemas =================
from app.schemas.stats import (
    # Enums
    RiskLevelEnum,
    # Dashboard
    DashboardStats,
    TeacherDashboardStats,
    SystemStats,
    # User stats
    UserStats,
    # Problem stats
    ProblemStats,
    # Submission stats
    DailyActivity,
    SubmissionStats,
    ActivityStats,
    # Plagiarism stats
    PlagiarismReportStats,
    PlagiarismReportDetail,
    PlagiarismComparison as StatsPlagiarismComparison,
    MethodComparison,
    SuspiciousSubmission,
    RepeatOffender,
)

# ================= Common Schemas =================
from app.schemas.common import (
    # Base
    BaseResponse,
    # Pagination
    PaginationParams,
    PaginatedResponse,
    # Date
    DateRange,
    # ID responses
    IdResponse,
    IdsResponse,
    # Error responses
    ErrorDetail,
    ErrorResponse as CommonErrorResponse,      # ✅ Alias từ ErrorResponse
    # Success responses
    SuccessResponse,
    MessageResponse as CommonMessageResponse,  # ✅ Alias từ MessageResponse
    # Health
    HealthCheckResponse,
    # Statistics
    SimpleStats,
    TimeSeriesPoint,
)


# ================= Helper Functions =================

def get_all_schemas() -> List[Any]:
    """Return list of all schema classes for documentation."""
    return [
        # Auth
        UserCreate, UserLogin, ChangePasswordRequest, UserResponse, Token,
        # Problem
        ProblemCreate, ProblemUpdate, ProblemResponse, ProblemListResponse,
        # Submission
        SubmissionCreate, SubmissionResponse, SubmissionListResponse, JudgeResult,
        # Plagiarism
        PlagiarismCheckRequest, PlagiarismReportResponse, PlagiarismSummaryResponse,
        # Stats
        DashboardStats, UserStats, ProblemStats, SubmissionStats,
        # Common
        PaginatedResponse, HealthCheckResponse, SuccessResponse,
    ]


def get_schema_by_name(name: str) -> Optional[Any]:
    """Get schema class by name."""
    schemas = {
        # Auth
        "UserCreate": UserCreate,
        "UserLogin": UserLogin,
        "UserResponse": UserResponse,
        "Token": Token,
        "MessageResponse": MessageResponse,
        "ErrorResponse": ErrorResponse,
        # Problem
        "ProblemCreate": ProblemCreate,
        "ProblemUpdate": ProblemUpdate,
        "ProblemResponse": ProblemResponse,
        "ProblemListResponse": ProblemListResponse,
        # Submission
        "SubmissionCreate": SubmissionCreate,
        "SubmissionResponse": SubmissionResponse,
        "SubmissionListResponse": SubmissionListResponse,
        "JudgeResult": JudgeResult,
        # Plagiarism
        "PlagiarismCheckRequest": PlagiarismCheckRequest,
        "PlagiarismReportResponse": PlagiarismReportResponse,
        "PlagiarismSummaryResponse": PlagiarismSummaryResponse,
        # Stats
        "DashboardStats": DashboardStats,
        "UserStats": UserStats,
        "ProblemStats": ProblemStats,
        "SubmissionStats": SubmissionStats,
        # Common
        "PaginatedResponse": PaginatedResponse,
        "HealthCheckResponse": HealthCheckResponse,
        "SuccessResponse": SuccessResponse,
    }
    return schemas.get(name)


def get_schema_module_info() -> dict:
    """Get information about all schema modules."""
    return {
        "auth": {
            "description": "Authentication and user management schemas",
            "schemas": ["UserCreate", "UserLogin", "Token", "UserResponse", "MessageResponse", "ErrorResponse"]
        },
        "problem": {
            "description": "Problem and test case schemas",
            "schemas": ["ProblemCreate", "ProblemUpdate", "ProblemResponse", "ProblemListResponse"]
        },
        "submission": {
            "description": "Submission and judging schemas",
            "schemas": ["SubmissionCreate", "SubmissionResponse", "SubmissionListResponse", "JudgeResult"]
        },
        "plagiarism": {
            "description": "Plagiarism detection schemas (including PI 3.2 comparison)",
            "schemas": ["PlagiarismCheckRequest", "PlagiarismReportResponse", "PlagiarismComparisonResponse"]
        },
        "stats": {
            "description": "Statistics and dashboard schemas",
            "schemas": ["DashboardStats", "UserStats", "ProblemStats", "SubmissionStats"]
        },
        "common": {
            "description": "Common reusable schemas",
            "schemas": ["PaginatedResponse", "HealthCheckResponse", "SuccessResponse", "ErrorDetail"]
        }
    }


# ================= Exports =================

__all__ = [
    # ===== Auth =====
    # Request
    "UserCreate",
    "UserLogin",
    "ChangePasswordRequest",
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
    "RefreshTokenRequest",
    "EmailVerificationRequest",
    "ResendVerificationRequest",
    "UserUpdate",  # ✅ THÊM DÒNG NÀY
    # Response
    "UserResponse",
    "UserDetailResponse",
    "Token",
    "TokenData",
    "MessageResponse",
    "ErrorResponse",
    "ValidationErrorResponse",
    # Admin
    "UserRoleUpdate",
    "UserStatusUpdate",
    # Enums
    "TokenType",
    
    # ===== Problem =====
    # Enums
    "ProblemDifficultyEnum",
    # TestCase
    "TestCaseSchema",
    "TestCaseResponse",
    "TestCaseListResponse",
    "SampleTestCaseResponse",
    # Request
    "ProblemCreate",
    "ProblemUpdate",
    "ProblemFilter",
    "BulkTestCaseCreate",
    # Response
    "ProblemResponse",
    "ProblemListResponse",
    "ProblemDetailResponse",
    "ProblemAdminResponse",
    "ProblemStatsResponse",
    "ProblemWithPagination",
    # Bulk
    "BulkTestCaseResponse",
    
    # ===== Submission =====
    # Enums
    "SubmissionStatusEnum",
    # Request
    "SubmissionCreate",
    "SubmissionFilter",
    "RejudgeRequest",
    # Response
    "SubmissionResponse",
    "SubmissionListResponse",
    "SubmissionDetailResponse",
    "SubmissionResultResponse",
    "SubmissionStatsResponse",
    "JudgeResult",
    "RejudgeResponse",
    "SubmissionQueueStatus",
    # WebSocket
    "SubmissionStatusMessage",
    "JudgeProgressMessage",
    
    # ===== Plagiarism =====
    # Enums
    "PlagiarismLevelEnum",
    # Request
    "PlagiarismCheckRequest",
    "PlagiarismScanRequest",
    "PlagiarismFilter",
    # Response
    "SubmissionInfo",
    "MatchedNodeInfo",
    "PlagiarismReportResponse",
    "PlagiarismPairResponse",
    "PlagiarismSummaryResponse",
    "PlagiarismStatsResponse",
    # PI 3.2
    "MethodComparisonDetail",
    "PlagiarismComparisonResponse",
    # Dashboard
    "TeacherPlagiarismDashboard",
    # Aliases
    "PlagiarismReport",
    "PlagiarismComparison",
    
    # ===== Stats =====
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
    "StatsPlagiarismComparison",
    "MethodComparison",
    "SuspiciousSubmission",
    "RepeatOffender",
    
    # ===== Common =====
    # Base
    "BaseResponse",
    # Pagination
    "PaginationParams",
    "PaginatedResponse",
    # Date
    "DateRange",
    # ID responses
    "IdResponse",
    "IdsResponse",
    # Error
    "ErrorDetail",
    "CommonErrorResponse",
    # Success
    "SuccessResponse",
    "CommonMessageResponse",
    # Health
    "HealthCheckResponse",
    # Stats
    "SimpleStats",
    "TimeSeriesPoint",
    
    # ===== Helpers =====
    "get_all_schemas",
    "get_schema_by_name",
    "get_schema_module_info",
]


print("=" * 60)
print("✅ SCHEMAS PACKAGE LOADED SUCCESSFULLY")
print(f"   Modules: auth, problem, submission, plagiarism, stats, common")
print(f"   Total schemas: {len(get_all_schemas())}")
print("=" * 60)