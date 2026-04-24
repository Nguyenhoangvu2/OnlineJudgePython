# backend/app/models/__init__.py

"""
Database models for Online Judge System.

This package contains all SQLAlchemy ORM models:
- User: User accounts and authentication
- Problem: Programming problems
- TestCase: Test cases for problems
- Submission: User submissions
- SubmissionResult: Detailed test case results
- PlagiarismReport: Plagiarism detection reports

Enums:
- UserRole: student, teacher, admin
- SubmissionStatus: pending, judging, accepted, etc.
- ProblemDifficulty: easy, medium, hard
- PlagiarismLevel: none, low, medium, high, very_high
"""

# ================= Core Models =================
from app.models.user import User, UserRole
from app.models.problem import Problem, ProblemDifficulty
from app.models.testcase import TestCase, OutputCheckerType
from app.models.submission import Submission, SubmissionResult, SubmissionStatus
from app.models.plagiarism_report import PlagiarismReport, PlagiarismLevel

# ================= Helper Functions =================
def get_all_models() -> list:
    """Return list of all model classes."""
    return [
        User,
        Problem,
        TestCase,
        Submission,
        SubmissionResult,
        PlagiarismReport,
    ]


def get_model_by_name(name: str):
    """Get model class by name."""
    models = {
        "User": User,
        "Problem": Problem,
        "TestCase": TestCase,
        "Submission": Submission,
        "SubmissionResult": SubmissionResult,
        "PlagiarismReport": PlagiarismReport,
    }
    return models.get(name)


# ================= Exports =================
__all__ = [
    # Core models
    "User",
    "Problem",
    "Submission",
    "SubmissionResult",
    "TestCase",
    "PlagiarismReport",
    
    # Enums
    "UserRole",
    "ProblemDifficulty",
    "SubmissionStatus",
    "OutputCheckerType",
    "PlagiarismLevel",
    
    # Helpers
    "get_all_models",
    "get_model_by_name",
]


print("=" * 60)
print("✅ MODELS PACKAGE LOADED SUCCESSFULLY")
print(f"   Models: {', '.join([m.__name__ for m in get_all_models()])}")
print("=" * 60)