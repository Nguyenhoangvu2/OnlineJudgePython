# backend/app/config.py

import os
from dotenv import load_dotenv
from typing import List, Optional
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Application settings loaded from environment variables."""
    
    # ================= APP CONFIGURATION =================
    APP_NAME: str = os.getenv("APP_NAME", "Online Judge Python")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    APP_ENV: str = os.getenv("APP_ENV", "development")  # development, staging, production
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # ================= DATABASE =================
    # PostgreSQL (recommended for production)
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "postgres")
    DB_NAME: str = os.getenv("DB_NAME", "onlinejudge")
    
    # Use SQLite for development, PostgreSQL for production
    USE_SQLITE: bool = os.getenv("USE_SQLITE", "True").lower() == "true"
    
    if USE_SQLITE:
        DATABASE_URL: str = f"sqlite+aiosqlite:///{BASE_DIR}/onlinejudge.db"
    else:
        DATABASE_URL: str = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    # Database pool settings
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "20"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    DB_POOL_RECYCLE: int = int(os.getenv("DB_POOL_RECYCLE", "3600"))
    DB_ECHO: bool = os.getenv("DB_ECHO", "False").lower() == "true"
    
    # ================= REDIS =================
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", None)
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    REDIS_URL: str = os.getenv("REDIS_URL", f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}")
    
    # Redis connection pool
    REDIS_MAX_CONNECTIONS: int = int(os.getenv("REDIS_MAX_CONNECTIONS", "20"))
    REDIS_SOCKET_TIMEOUT: int = int(os.getenv("REDIS_SOCKET_TIMEOUT", "5"))
    
    # ================= JWT / SECURITY =================
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production-2026")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    RESET_TOKEN_EXPIRE_HOURS: int = int(os.getenv("RESET_TOKEN_EXPIRE_HOURS", "1"))
    
    # Password hashing
    BCRYPT_ROUNDS: int = int(os.getenv("BCRYPT_ROUNDS", "12"))
    
    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    RATE_LIMIT_PER_HOUR: int = int(os.getenv("RATE_LIMIT_PER_HOUR", "1000"))
    ENABLE_RATE_LIMITING: bool = os.getenv("ENABLE_RATE_LIMITING", "True").lower() == "true"
    
    # ================= DOCKER SANDBOX =================
    DOCKER_TIMEOUT_SECONDS: int = int(os.getenv("DOCKER_TIMEOUT_SECONDS", "5"))
    DOCKER_MEMORY_LIMIT_MB: int = int(os.getenv("DOCKER_MEMORY_LIMIT_MB", "256"))
    DOCKER_CPU_LIMIT: float = float(os.getenv("DOCKER_CPU_LIMIT", "0.5"))
    DOCKER_NETWORK_DISABLED: bool = os.getenv("DOCKER_NETWORK_DISABLED", "True").lower() == "true"
    DOCKER_READ_ONLY: bool = os.getenv("DOCKER_READ_ONLY", "True").lower() == "true"
    
    # Docker image
    DOCKER_PYTHON_IMAGE: str = os.getenv("DOCKER_PYTHON_IMAGE", "python:3.11-slim")
    
    # ================= CELERY =================
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", f"redis://{REDIS_HOST}:{REDIS_PORT}/1")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", f"redis://{REDIS_HOST}:{REDIS_PORT}/2")
    CELERY_TASK_TRACK_STARTED: bool = os.getenv("CELERY_TASK_TRACK_STARTED", "True").lower() == "true"
    CELERY_TASK_TIME_LIMIT: int = int(os.getenv("CELERY_TASK_TIME_LIMIT", "30"))
    CELERY_WORKER_CONCURRENCY: int = int(os.getenv("CELERY_WORKER_CONCURRENCY", "4"))
    
    # ================= PLAGIARISM =================
    PLAGIARISM_SIMILARITY_THRESHOLD: float = float(os.getenv("PLAGIARISM_SIMILARITY_THRESHOLD", "0.7"))
    PLAGIARISM_HIGH_RISK_THRESHOLD: float = float(os.getenv("PLAGIARISM_HIGH_RISK_THRESHOLD", "0.85"))
    PLAGIARISM_MEDIUM_RISK_THRESHOLD: float = float(os.getenv("PLAGIARISM_MEDIUM_RISK_THRESHOLD", "0.5"))
    PLAGIARISM_LOW_RISK_THRESHOLD: float = float(os.getenv("PLAGIARISM_LOW_RISK_THRESHOLD", "0.3"))
    
    # Periodic scan interval (hours)
    PLAGIARISM_SCAN_INTERVAL_HOURS: int = int(os.getenv("PLAGIARISM_SCAN_INTERVAL_HOURS", "6"))
    
    # ================= CORS =================
    ALLOWED_ORIGINS: List[str] = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:5173,http://localhost:8080"
    ).split(",")
    
    ALLOWED_HOSTS: List[str] = os.getenv(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1"
    ).split(",")
    
    # ================= FILE UPLOAD =================
    MAX_CODE_SIZE_MB: int = int(os.getenv("MAX_CODE_SIZE_MB", "1"))
    MAX_CODE_SIZE_BYTES: int = MAX_CODE_SIZE_MB * 1024 * 1024
    
    ALLOWED_CODE_EXTENSIONS: List[str] = [".py", ".txt"]
    
    # ================= LOGGING =================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")  # json or text
    LOG_FILE: str = os.getenv("LOG_FILE", "app.log")
    
    # ================= MONITORING =================
    SENTRY_DSN: Optional[str] = os.getenv("SENTRY_DSN", None)
    PROMETHEUS_ENABLED: bool = os.getenv("PROMETHEUS_ENABLED", "False").lower() == "true"
    
    # ================= ADMIN =================
    ADMIN_WHITELIST_IPS: List[str] = os.getenv("ADMIN_WHITELIST_IPS", "127.0.0.1,::1").split(",")
    
    # ================= EMAIL (optional) =================
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "True").lower() == "true"
    EMAIL_FROM: str = os.getenv("EMAIL_FROM", "noreply@onlinejudge.com")
    
    # ================= CACHE =================
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "300"))  # 5 minutes
    PROBLEM_CACHE_TTL: int = int(os.getenv("PROBLEM_CACHE_TTL", "300"))
    SUBMISSION_CACHE_TTL: int = int(os.getenv("SUBMISSION_CACHE_TTL", "60"))
    
    # ================= PERFORMANCE =================
    SLOW_REQUEST_THRESHOLD_MS: int = int(os.getenv("SLOW_REQUEST_THRESHOLD_MS", "1000"))
    ENABLE_COMPRESSION: bool = os.getenv("ENABLE_COMPRESSION", "True").lower() == "true"
    ENABLE_REQUEST_TIMEOUT: bool = os.getenv("ENABLE_REQUEST_TIMEOUT", "True").lower() == "true"
    REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))
    
    # ================= FEATURE FLAGS =================
    ENABLE_PLAGIARISM_DETECTION: bool = os.getenv("ENABLE_PLAGIARISM_DETECTION", "True").lower() == "true"
    ENABLE_EMAIL_VERIFICATION: bool = os.getenv("ENABLE_EMAIL_VERIFICATION", "False").lower() == "true"
    ENABLE_TEACHER_APPROVAL: bool = os.getenv("ENABLE_TEACHER_APPROVAL", "True").lower() == "true"
    
    # ================= HELPER PROPERTIES =================
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.APP_ENV == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.APP_ENV == "production"
    
    @property
    def is_staging(self) -> bool:
        """Check if running in staging mode."""
        return self.APP_ENV == "staging"
    
    @property
    def database_url_display(self) -> str:
        """Get database URL for display (hides password)."""
        if self.USE_SQLITE:
            return self.DATABASE_URL
        return self.DATABASE_URL.replace(self.DB_PASSWORD, "***")
    
    @property
    def celery_broker_display(self) -> str:
        """Get Celery broker URL for display (hides password)."""
        return self.CELERY_BROKER_URL.replace(self.REDIS_PASSWORD or "", "***")
    
    def get_all_settings(self) -> dict:
        """Get all settings as dictionary."""
        return {
            "app": {
                "name": self.APP_NAME,
                "version": self.APP_VERSION,
                "env": self.APP_ENV,
                "debug": self.DEBUG,
                "host": self.HOST,
                "port": self.PORT,
            },
            "database": {
                "url": self.database_url_display,
                "pool_size": self.DB_POOL_SIZE,
                "echo": self.DB_ECHO,
            },
            "redis": {
                "url": self.REDIS_URL,
            },
            "security": {
                "algorithm": self.ALGORITHM,
                "access_token_expiry_minutes": self.ACCESS_TOKEN_EXPIRE_MINUTES,
                "refresh_token_expiry_days": self.REFRESH_TOKEN_EXPIRE_DAYS,
            },
            "plagiarism": {
                "threshold": self.PLAGIARISM_SIMILARITY_THRESHOLD,
                "scan_interval_hours": self.PLAGIARISM_SCAN_INTERVAL_HOURS,
            },
            "rate_limiting": {
                "enabled": self.ENABLE_RATE_LIMITING,
                "per_minute": self.RATE_LIMIT_PER_MINUTE,
                "per_hour": self.RATE_LIMIT_PER_HOUR,
            },
        }
    
    def validate(self) -> bool:
        """Validate required settings."""
        errors = []
        
        # Check required secrets in production
        if self.is_production:
            if self.SECRET_KEY == "your-secret-key-change-in-production-2026":
                errors.append("SECRET_KEY must be changed in production")
            if not self.DB_PASSWORD or self.DB_PASSWORD == "postgres":
                errors.append("DB_PASSWORD must be set in production")
        
        # Check Docker availability if enabled
        if self.ENABLE_PLAGIARISM_DETECTION:
            import shutil
            if not shutil.which("docker"):
                errors.append("Docker is required for plagiarism detection but not found")
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")
        
        return True


# ================= SINGLETON INSTANCE =================
settings = Settings()


# ================= CONFIGURATION CHECK =================
def check_configuration() -> dict:
    """Check configuration and return status."""
    return {
        "environment": settings.APP_ENV,
        "database": "SQLite" if settings.USE_SQLITE else "PostgreSQL",
        "redis": "configured",
        "docker": "available" if settings.ENABLE_PLAGIARISM_DETECTION else "disabled",
        "rate_limiting": "enabled" if settings.ENABLE_RATE_LIMITING else "disabled",
        "plagiarism": "enabled" if settings.ENABLE_PLAGIARISM_DETECTION else "disabled",
    }


# ================= EXPORTS =================
__all__ = [
    "settings",
    "Settings",
    "check_configuration",
    "BASE_DIR",
]


# ================= INITIALIZATION LOGGING =================
if settings.DEBUG:
    print("=" * 50)
    print("✅ Settings loaded successfully!")
    print(f"   Environment: {settings.APP_ENV}")
    print(f"   Database: {settings.database_url_display}")
    print(f"   Redis: {settings.REDIS_URL}")
    print(f"   Debug mode: {settings.DEBUG}")
    print("=" * 50)