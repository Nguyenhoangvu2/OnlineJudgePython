# backend/app/core/database.py

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Optional, Any, Dict
import logging
import asyncio
from datetime import datetime

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
    AsyncEngine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError, OperationalError

# from app.config import settings  # TẠM COMMENT - sẽ tạo sau

logger = logging.getLogger(__name__)


# ================= TEMPORARY SETTINGS (until config.py is created) =================
class TempSettings:
    DEBUG = True
    DATABASE_URL = "sqlite+aiosqlite:///./online_judge.db"
    # For PostgreSQL, use:
    # DATABASE_URL = "postgresql+asyncpg://user:pass@localhost:5432/onlinejudge"

settings = TempSettings()


# ================= BASE MODEL =================
class Base(DeclarativeBase):
    """Base model class with common utilities"""
    
    __abstract__ = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model instance to dictionary"""
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
        }
    
    def update(self, data: Dict[str, Any]) -> None:
        """Update model from dictionary"""
        for key, value in data.items():
            if hasattr(self, key) and value is not None:
                setattr(self, key, value)


# ================= ENGINE CONFIGURATION =================
def create_engine_with_retry(
    url: str,
    max_retries: int = 3,
    retry_delay: float = 1.0
) -> AsyncEngine:
    """Create async engine with retry logic (supports SQLite and PostgreSQL)"""
    
    # Check if using SQLite (no pool settings needed)
    is_sqlite = url.startswith("sqlite")
    
    for attempt in range(max_retries):
        try:
            if is_sqlite:
                # SQLite - no pool settings
                engine = create_async_engine(
                    url,
                    echo=getattr(settings, "DEBUG", False),
                    future=True,
                )
            else:
                # PostgreSQL - with pool settings
                engine = create_async_engine(
                    url,
                    echo=getattr(settings, "DEBUG", False),
                    echo_pool=getattr(settings, "DEBUG", False),
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    pool_size=20,
                    max_overflow=10,
                    pool_timeout=30,
                    future=True,
                )
            logger.info(f"✅ Database engine created (attempt {attempt + 1})")
            return engine
        except Exception as e:
            logger.warning(f"Failed to create engine (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                asyncio.run(asyncio.sleep(retry_delay))  # ✅ SỬA: thêm asyncio.run()
            else:
                logger.error("❌ Failed to create database engine")
                raise

    raise RuntimeError("Failed to create database engine")


# Create engine
engine = create_engine_with_retry(settings.DATABASE_URL)


# ================= EVENT LISTENERS (chỉ cho PostgreSQL) =================
# Chỉ thêm event listeners khi không dùng SQLite
if not settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def receive_connect(dbapi_connection, connection_record):
        """Called when a new database connection is created"""
        logger.debug("New database connection established")

    @event.listens_for(engine.sync_engine, "checkout")
    def receive_checkout(dbapi_connection, connection_record, connection_proxy):
        """Called when a connection is checked out from pool"""
        logger.debug("Database connection checked out from pool")

    @event.listens_for(engine.sync_engine, "checkin")
    def receive_checkin(dbapi_connection, connection_record):
        """Called when a connection is returned to pool"""
        logger.debug("Database connection returned to pool")

    @event.listens_for(engine.sync_engine, "close")
    def receive_close(dbapi_connection, connection_record):
        """Called when a connection is closed"""
        logger.debug("Database connection closed")


# ================= SESSION FACTORY =================
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ================= DEPENDENCY INJECTION =================
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a database session.
    Session is automatically closed after request.
    """
    async with AsyncSessionLocal() as session:
        try:
            logger.debug("Database session created")
            yield session
        except Exception as e:
            logger.error(f"Database session error: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()
            logger.debug("Database session closed")


# ================= SESSION CONTEXT MANAGER =================
@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager for database sessions (for background tasks, scripts).
    
    Usage:
        async with get_db_context() as db:
            user = await db.get(User, 1)
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ================= HEALTH CHECK =================
async def check_database_health() -> Dict[str, Any]:
    """Check database connectivity and health"""
    try:
        async with AsyncSessionLocal() as session:
            # Execute simple query
            await session.execute(text("SELECT 1"))
            
            # Try to get version (different for SQLite vs PostgreSQL)
            is_sqlite = settings.DATABASE_URL.startswith("sqlite")
            if is_sqlite:
                version_result = await session.execute(text("SELECT sqlite_version()"))
                version = version_result.scalar()
                db_type = "sqlite"
            else:
                version_result = await session.execute(text("SELECT version()"))
                version = version_result.scalar()
                db_type = "postgresql"
            
            return {
                "status": "healthy",
                "connected": True,
                "type": db_type,
                "version": version.split()[0] if version else "unknown",
                "timestamp": datetime.utcnow().isoformat()
            }
    except OperationalError as e:
        logger.error(f"Database health check failed (connection error): {e}")
        return {
            "status": "unhealthy",
            "connected": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "connected": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


# ================= INITIALIZATION =================
async def init_db(drop_first: bool = False) -> None:
    """
    Initialize database - create all tables.
    
    Args:
        drop_first: If True, drop all existing tables first (DANGER: data loss!)
    """
    if drop_first:
        logger.warning("⚠️ Dropping all tables - data will be lost!")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.info("All tables dropped")
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("✅ Database tables created/verified")


async def reset_db() -> None:
    """
    Reset database - drop and recreate all tables.
    For development use only!
    """
    logger.warning("⚠️ Resetting database - ALL DATA WILL BE LOST!")
    await init_db(drop_first=True)


# ================= MIGRATION HELPERS =================
async def get_table_names() -> list[str]:
    """Get list of all table names in the database"""
    is_sqlite = settings.DATABASE_URL.startswith("sqlite")
    
    async with AsyncSessionLocal() as session:
        if is_sqlite:
            result = await session.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            )
        else:
            result = await session.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
            )
        return [row[0] for row in result.fetchall()]


async def table_exists(table_name: str) -> bool:
    """Check if a table exists in the database"""
    tables = await get_table_names()
    return table_name in tables


async def get_row_count(table_name: str) -> int:
    """Get row count for a table"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        return result.scalar() or 0


# ================= CONNECTION POOL MONITORING =================
async def get_pool_status() -> Dict[str, Any]:
    """Get connection pool status"""
    is_sqlite = settings.DATABASE_URL.startswith("sqlite")
    
    if is_sqlite:
        return {
            "size": 1,
            "checked_in": 1,
            "overflow": 0,
            "total": 1,
            "checked_out": 0,
            "note": "SQLite does not support connection pooling"
        }
    
    try:
        pool = engine.pool
        return {
            "size": pool.size(),
            "checked_in": pool.checkedin(),
            "overflow": pool.overflow(),
            "total": pool.total(),
            "checked_out": pool.checkedout(),
        }
    except Exception as e:
        logger.error(f"Failed to get pool status: {e}")
        return {
            "error": str(e),
            "note": "Unable to retrieve pool status"
        }


# ================= SHUTDOWN =================
async def close_db() -> None:
    """Close database engine and connection pool"""
    if engine:
        await engine.dispose()
        logger.info("Database engine disposed")


# ================= RETRY DECORATOR =================
def retry_on_deadlock(max_retries: int = 3, retry_delay: float = 0.1):
    """
    Decorator to retry on database deadlock or operational errors.
    
    Usage:
        @retry_on_deadlock(max_retries=3)
        async def update_user(db, user_id):
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except OperationalError as e:
                    last_exception = e
                    error_msg = str(e).lower()
                    if "deadlock" in error_msg or "lock" in error_msg:
                        logger.warning(f"Deadlock detected, retrying (attempt {attempt + 1}/{max_retries})")
                        await asyncio.sleep(retry_delay * (attempt + 1))
                        continue
                    raise
                except Exception as e:
                    raise
            raise last_exception
        return wrapper
    return decorator


# ================= EXPORTS =================
__all__ = [
    # Core
    "Base",
    "engine",
    "AsyncSessionLocal",
    "get_db",
    "get_db_context",
    
    # Initialization
    "init_db",
    "reset_db",
    "close_db",
    
    # Health & Monitoring
    "check_database_health",
    "get_pool_status",
    
    # Utilities
    "get_table_names",
    "table_exists",
    "get_row_count",
    "retry_on_deadlock",
]


print("=" * 60)
print("✅ DATABASE MODULE LOADED SUCCESSFULLY")
print(f"   Database URL: {settings.DATABASE_URL}")
is_sqlite = settings.DATABASE_URL.startswith("sqlite")
print(f"   Type: {'SQLite' if is_sqlite else 'PostgreSQL'}")
print("=" * 60)