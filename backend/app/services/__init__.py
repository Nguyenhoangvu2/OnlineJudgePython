# backend/app/services/__init__.py

"""
Business logic services for Online Judge System.

This package contains all service classes that handle:
- Code judging with Docker sandbox
- Plagiarism detection using AST
- Submission management
- Problem management
"""

from app.services.judge_service import JudgeService, JudgePool
from app.services.plagiarism_service import PlagiarismService, BatchPlagiarismScanner
from app.services.submission_service import SubmissionService
from app.services.problem_service import ProblemService

# ================= Helper Functions =================

def get_judge_service() -> JudgeService:
    """
    Get a new instance of JudgeService.
    
    Returns:
        JudgeService: Service for judging submissions
    """
    return JudgeService()


def get_judge_pool(max_workers: int = 4) -> JudgePool:
    """
    Get a new instance of JudgePool.
    
    Args:
        max_workers: Maximum number of concurrent judge workers
    
    Returns:
        JudgePool: Pool of judge workers for batch processing
    """
    return JudgePool(max_workers=max_workers)


def get_plagiarism_service(threshold: float = 0.7) -> PlagiarismService:
    """
    Get a new instance of PlagiarismService.
    
    Args:
        threshold: Similarity threshold for plagiarism detection (0.0-1.0)
    
    Returns:
        PlagiarismService: Service for plagiarism detection
    """
    return PlagiarismService(threshold=threshold)


def get_batch_scanner() -> BatchPlagiarismScanner:
    """
    Get a new instance of BatchPlagiarismScanner.
    
    Returns:
        BatchPlagiarismScanner: Scanner for batch plagiarism detection
    """
    return BatchPlagiarismScanner()


def get_submission_service(db_session) -> SubmissionService:
    """
    Get a new instance of SubmissionService.
    
    Args:
        db_session: SQLAlchemy async session
    
    Returns:
        SubmissionService: Service for submission management
    """
    return SubmissionService(db_session)


def get_problem_service(db_session) -> ProblemService:
    """
    Get a new instance of ProblemService.
    
    Args:
        db_session: SQLAlchemy async session
    
    Returns:
        ProblemService: Service for problem management
    """
    return ProblemService(db_session)


# ================= Service Info =================

def get_services_info() -> dict:
    """Get information about all available services."""
    return {
        "judge_service": {
            "class": "JudgeService",
            "description": "Dịch vụ chấm bài với Docker sandbox",
            "methods": ["judge_submission", "check_code_safety"]
        },
        "judge_pool": {
            "class": "JudgePool",
            "description": "Pool xử lý nhiều bài nộp đồng thời",
            "methods": ["judge_batch"]
        },
        "plagiarism_service": {
            "class": "PlagiarismService",
            "description": "Dịch vụ phát hiện đạo văn bằng AST",
            "methods": ["detect_plagiarism", "compare_methods", "generate_report"]
        },
        "batch_scanner": {
            "class": "BatchPlagiarismScanner",
            "description": "Quét đạo văn hàng loạt",
            "methods": ["scan_problem", "scan_multiple_problems"]
        },
        "submission_service": {
            "class": "SubmissionService",
            "description": "Quản lý bài nộp",
            "methods": ["create_submission", "get_user_submissions", "rejudge_submission"]
        },
        "problem_service": {
            "class": "ProblemService",
            "description": "Quản lý bài tập",
            "methods": ["create_problem", "update_problem", "list_problems", "get_problem_statistics"]
        }
    }


# ================= Exports =================

__all__ = [
    # Judge services
    "JudgeService",
    "JudgePool",
    
    # Plagiarism services
    "PlagiarismService",
    "BatchPlagiarismScanner",
    
    # Core services
    "SubmissionService",
    "ProblemService",
    
    # Factory functions
    "get_judge_service",
    "get_judge_pool",
    "get_plagiarism_service",
    "get_batch_scanner",
    "get_submission_service",
    "get_problem_service",
    
    # Info
    "get_services_info",
]


print("=" * 60)
print("✅ SERVICES PACKAGE LOADED SUCCESSFULLY")
print(f"   Services: JudgeService, PlagiarismService, SubmissionService, ProblemService")
print("=" * 60)