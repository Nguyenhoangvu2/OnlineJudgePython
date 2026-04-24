# backend/app/__init__.py

"""
Backend package - Online Judge Python

Hệ thống chấm bài lập trình Python tự động tích hợp phát hiện đạo văn mã nguồn.

This package contains:
- API endpoints (RESTful)
- Database models (SQLAlchemy)
- Business logic services
- Utility functions
- Background workers (Celery)
"""

__version__ = "1.0.0"
__author__ = "Online Judge Team"
__description__ = "Automated Python code judging system with plagiarism detection"
__license__ = "MIT"

# ================= PACKAGE METADATA =================
PACKAGE_INFO = {
    "name": "online-judge-python",
    "version": __version__,
    "author": __author__,
    "description": __description__,
    "license": __license__,
}


def get_package_info() -> dict:
    """Get package metadata."""
    return PACKAGE_INFO.copy()


def get_version() -> str:
    """Get package version."""
    return __version__


def get_package_requirements() -> list:
    """Get list of main requirements."""
    return [
        "fastapi",
        "uvicorn",
        "sqlalchemy",
        "alembic",
        "pydantic",
        "python-jose",
        "passlib",
        "bcrypt",
        "python-multipart",
        "redis",
        "celery",
        "docker",
        "psutil",
        "httpx",
        "python-dotenv",
        "aiosqlite",
        "asyncpg",
        "aioredis",
    ]


def get_package_features() -> dict:
    """Get package features description."""
    return {
        "core": {
            "authentication": "JWT-based authentication with refresh tokens",
            "authorization": "Role-based access control (Student, Teacher, Admin)",
            "database": "Async SQLAlchemy with SQLite/PostgreSQL support",
            "caching": "Redis-based caching",
            "queue": "Celery async task processing",
        },
        "judging": {
            "sandbox": "Docker-based secure code execution",
            "language": "Python 3.10+ support",
            "limits": "CPU, memory, and time limits",
            "test_cases": "Multiple test cases with weights",
        },
        "plagiarism": {
            "detection": "AST-based similarity detection",
            "thresholds": "Configurable similarity thresholds",
            "comparison": "AST vs Text-based method comparison (PI 3.2)",
            "reports": "Detailed plagiarism reports for teachers",
        },
        "api": {
            "docs": "Automatic OpenAPI documentation",
            "websocket": "Real-time notifications",
            "rate_limiting": "Configurable rate limits",
            "pagination": "Standard pagination for all lists",
        },
    }


def print_package_info():
    """Print package information."""
    print("=" * 60)
    print(f"📦 {PACKAGE_INFO['name']} v{PACKAGE_INFO['version']}")
    print("=" * 60)
    print(f"   Author: {PACKAGE_INFO['author']}")
    print(f"   Description: {PACKAGE_INFO['description']}")
    print(f"   License: {PACKAGE_INFO['license']}")
    print("=" * 60)
    print("\n📚 Features:")
    for category, features in get_package_features().items():
        print(f"\n  {category.upper()}:")
        for name, desc in features.items():
            print(f"    - {name}: {desc}")
    print("=" * 60)


# ================= EXPORTS =================
__all__ = [
    "__version__",
    "__author__",
    "__description__",
    "__license__",
    "PACKAGE_INFO",
    "get_package_info",
    "get_version",
    "get_package_requirements",
    "get_package_features",
    "print_package_info",
]


# ================= INITIALIZATION =================
if __name__ != "__main__":
    # Only print when imported (not when run directly)
    pass