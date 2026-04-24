# backend/app/main.py

"""
Online Judge Python - FastAPI Application

Hệ thống chấm bài lập trình Python tự động tích hợp phát hiện đạo văn mã nguồn.
"""

from fastapi import FastAPI, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, text
from datetime import datetime, timezone, timedelta
import logging
import time
import asyncio
from typing import Optional

# Custom imports
from app.config import settings
from app.core.database import engine, Base, get_db, check_database_health, AsyncSessionLocal
from app.core.redis_client import redis_client
from app.core.websocket_manager import ws_manager
from app.middleware import setup_all_middleware as setup_middleware
from app.api.v1 import auth, problems, submissions, plagiarism, users, stats, admin
from app.api.v1 import websocket as websocket_router
from app.models.user import User
from app.models.problem import Problem
from app.models.submission import Submission, SubmissionStatus

# Rate limiting
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Structured logging
import structlog
from structlog.processors import JSONRenderer, TimeStamper

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ================= LOGGING CONFIGURATION =================
def setup_logging():
    """Configure structured logging."""
    # Basic logging
    logging.basicConfig(
        level=logging.INFO if not settings.DEBUG else logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('app.log')
        ]
    )
    
    # Structured logging for production
    if not settings.DEBUG:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                TimeStamper(fmt="iso"),
                JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

setup_logging()


# ================= LIFESPAN MANAGER =================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời của ứng dụng."""
    logger.info("🚀 Starting Online Judge API...")
    start_time = time.time()
    
    # Initialize database
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            logger.info("✅ Database tables created/verified")
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise
    
    # Initialize Redis
    try:
        await redis_client.connect()
        await redis_client.ping()
        logger.info("✅ Redis connected")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
        # Continue without Redis (fallback mode)
    
    # Initialize WebSocket Manager
    try:
        await ws_manager.initialize()
        logger.info("✅ WebSocket manager initialized")
    except Exception as e:
        logger.warning(f"⚠️ WebSocket manager initialization failed: {e}")
    
    # Initialize Celery workers (optional)
    try:
        from app.core.celery_app import ping_workers
        workers = await ping_workers()
        logger.info(f"✅ Celery workers: {len(workers)} active")
    except Exception as e:
        logger.warning(f"⚠️ Celery workers not available: {e}")
    
    # Seed initial data if needed
    try:
        await seed_initial_data()
    except Exception as e:
        logger.warning(f"⚠️ Data seeding failed: {e}")
    
    startup_time = time.time() - start_time
    logger.info(f"✅ Application started in {startup_time:.2f}s")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down...")
    shutdown_start = time.time()
    
    # Close WebSocket manager
    try:
        await ws_manager.shutdown()
        logger.info("✅ WebSocket manager closed")
    except Exception as e:
        logger.warning(f"Failed to close WebSocket manager: {e}")
    
    # Close Redis
    try:
        await redis_client.close()
        logger.info("✅ Redis connection closed")
    except Exception as e:
        logger.warning(f"Failed to close Redis: {e}")
    
    # Close database
    try:
        await engine.dispose()
        logger.info("✅ Database connections closed")
    except Exception as e:
        logger.warning(f"Failed to close database: {e}")
    
    shutdown_time = time.time() - shutdown_start
    logger.info(f"✅ Shutdown complete in {shutdown_time:.2f}s")


async def seed_initial_data():
    """Seed initial data for development/testing."""
    if settings.DEBUG:
        async with AsyncSessionLocal() as db:
            # Check if admin user exists
            admin_exists = await db.scalar(
                select(User).where(User.username == "admin")
            )
            
            if not admin_exists:
                from app.core.security import get_password_hash
                
                admin = User(
                    username="admin",
                    email="admin@example.com",
                    full_name="Administrator",
                    hashed_password=get_password_hash("Admin123!"),
                    role="admin",
                    is_active=True,
                    is_verified=True
                )
                db.add(admin)
                await db.commit()
                logger.info("✅ Created default admin user")


# ================= CREATE FASTAPI APP =================
app = FastAPI(
    title="Online Judge Python",
    description="""
    ## Hệ thống chấm bài lập trình Python tự động
    
    ### Tính năng chính:
    - 📝 **Nộp bài và chấm điểm tự động** - Chạy code trong Docker sandbox an toàn
    - 🔍 **Phát hiện đạo văn mã nguồn** - Sử dụng thuật toán phân tích AST
    - 📊 **Dashboard thống kê** - Cho sinh viên và giảng viên
    - 🐳 **Sandbox an toàn** - Cách ly code với Docker
    - 🔐 **Xác thực JWT** - Access token và refresh token
    - 👥 **Phân quyền người dùng** - Student, Teacher, Admin
    - 🔔 **Real-time notifications** - WebSocket cho cập nhật实时
    
    ### Vai trò người dùng:
    - 👨‍🎓 **Sinh viên**: Xem bài tập, nộp bài, xem kết quả, lịch sử nộp bài
    - 👨‍🏫 **Giảng viên**: Quản lý bài tập, chấm bài, xem báo cáo đạo văn
    - 👑 **Quản trị viên**: Quản lý người dùng, hệ thống, thống kê
    
    ### WebSocket Events:
    - `submission_status` - Cập nhật trạng thái bài nộp
    - `judge_progress` - Tiến trình chấm bài
    - `plagiarism_alert` - Cảnh báo đạo văn (cho giáo viên)
    - `leaderboard_update` - Cập nhật bảng xếp hạng
    - `system_announcement` - Thông báo hệ thống
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ================= RATE LIMITING =================
limiter = Limiter(key_func=get_remote_address, default_limits=["200/hour"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ================= MIDDLEWARE =================
# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "*"  # Tạm thời cho phép tất cả để test
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "Accept",
        "Origin",
        "X-Requested-With",
        "X-Request-ID",
        "X-Correlation-ID"
    ],
    expose_headers=[
        "X-Request-ID", 
        "X-Execution-Time", 
        "X-Correlation-ID",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Reset"
    ],
    max_age=3600,
)

# Setup custom middleware (logging, rate limiting, security headers)
setup_middleware(app)


# ================= EXCEPTION HANDLERS =================
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": _utc_now().isoformat(),
            "path": request.url.path
        },
        headers={
            "X-Error-Code": str(exc.status_code),
            "X-Error-Time": _utc_now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions."""
    logger.error(
        "Unhandled exception",
        exc_info=exc,
        extra={
            "path": request.url.path,
            "method": request.method,
            "client_ip": request.client.host if request.client else None
        }
    )
    
    # Don't expose internal errors in production
    error_message = "Internal server error" if not settings.DEBUG else str(exc)
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": error_message,
            "status_code": 500,
            "timestamp": _utc_now().isoformat(),
            "path": request.url.path
        }
    )


@app.exception_handler(WebSocketDisconnect)
async def websocket_disconnect_handler(request: Request, exc: WebSocketDisconnect):
    """Handle WebSocket disconnections gracefully."""
    logger.info(f"WebSocket disconnected: code={exc.code}")
    return None


# ================= API ROUTERS =================
# Version 1 API routes
api_v1_prefix = "/api/v1"

app.include_router(auth.router, prefix=f"{api_v1_prefix}", tags=["Authentication"])
app.include_router(users.router, prefix=f"{api_v1_prefix}", tags=["Users"])
app.include_router(problems.router, prefix=f"{api_v1_prefix}", tags=["Problems"])
app.include_router(submissions.router, prefix=f"{api_v1_prefix}", tags=["Submissions"])
app.include_router(plagiarism.router, prefix=f"{api_v1_prefix}", tags=["Plagiarism"])
app.include_router(stats.router, prefix=f"{api_v1_prefix}", tags=["Statistics"])
app.include_router(admin.router, prefix=f"{api_v1_prefix}", tags=["Admin"])
app.include_router(websocket_router.router, tags=["WebSocket"])


# ================= HEALTH CHECK ENDPOINTS =================
@app.get("/", tags=["Health"])
@limiter.limit("100/minute")
async def root(request: Request):
    """Root endpoint with API information."""
    return {
        "name": "Online Judge Python",
        "version": settings.APP_VERSION,
        "status": "running",
        "environment": "development" if settings.DEBUG else "production",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "api_prefix": "/api/v1",
        "websocket": "/ws",
        "timestamp": _utc_now().isoformat()
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint for container orchestration.
    Returns detailed health status of all components.
    """
    # Check database
    db_healthy = await check_database_health()
    
    # Check Redis
    redis_healthy = False
    redis_latency = None
    try:
        start = time.time()
        await redis_client.ping()
        redis_latency = (time.time() - start) * 1000
        redis_healthy = True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
    
    # Check Celery workers
    celery_healthy = False
    celery_workers = 0
    try:
        from app.core.celery_app import ping_workers
        workers = await ping_workers()
        celery_healthy = len(workers) > 0
        celery_workers = len(workers)
    except Exception as e:
        logger.warning(f"Celery health check failed: {e}")
    
    # Check WebSocket
    websocket_healthy = ws_manager.manager.get_connection_count() >= 0
    
    overall_status = "healthy"
    if not db_healthy["connected"]:
        overall_status = "unhealthy"
    elif not redis_healthy:
        overall_status = "degraded"
    
    return {
        "status": overall_status,
        "timestamp": _utc_now().isoformat(),
        "uptime_seconds": time.time() - app.state.get("start_time", time.time()),
        "components": {
            "database": {
                "status": "connected" if db_healthy["connected"] else "disconnected",
                "version": db_healthy.get("version", "unknown"),
                "latency_ms": db_healthy.get("latency_ms")
            },
            "redis": {
                "status": "connected" if redis_healthy else "disconnected",
                "latency_ms": redis_latency
            },
            "celery": {
                "status": "available" if celery_healthy else "unavailable",
                "workers": celery_workers
            },
            "websocket": {
                "status": "available" if websocket_healthy else "degraded",
                "active_connections": ws_manager.manager.get_connection_count(),
                "unique_users": ws_manager.manager.get_unique_users_count()
            }
        }
    }


@app.get("/ready", tags=["Health"])
async def readiness_check():
    """
    Readiness probe for Kubernetes.
    Checks if the application is ready to accept traffic.
    """
    # Check database connection
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        db_ready = True
    except Exception:
        db_ready = False
    
    # Check Redis connection
    try:
        await redis_client.ping()
        redis_ready = True
    except Exception:
        redis_ready = False
    
    if db_ready and redis_ready:
        return {
            "status": "ready", 
            "timestamp": _utc_now().isoformat(),
            "ready": True
        }
    else:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "timestamp": _utc_now().isoformat(),
                "database_ready": db_ready,
                "redis_ready": redis_ready,
                "ready": False
            }
        )


@app.get("/metrics", tags=["Monitoring"])
@limiter.limit("60/minute")
async def get_metrics(request: Request):
    """
    Simple metrics endpoint for monitoring.
    (In production, use Prometheus)
    """
    # Get queue length
    queue_length = await redis_client.get_queue_length()
    
    # Get database stats
    async with AsyncSessionLocal() as db:
        total_users = await db.scalar(select(func.count()).select_from(User)) or 0
        total_problems = await db.scalar(select(func.count()).select_from(Problem)) or 0
        total_submissions = await db.scalar(select(func.count()).select_from(Submission)) or 0
        
        # Active users in last 24h
        day_ago = _utc_now() - timedelta(days=1)
        active_users = await db.scalar(
            select(func.count()).select_from(Submission)
            .where(Submission.submitted_at >= day_ago)
            .distinct(Submission.user_id)
        ) or 0
    
    # WebSocket metrics
    ws_connections = ws_manager.manager.get_connection_count()
    ws_users = ws_manager.manager.get_unique_users_count()
    ws_messages = ws_manager.manager.total_messages_sent
    ws_errors = ws_manager.manager.total_errors
    
    return {
        "timestamp": _utc_now().isoformat(),
        "queues": {
            "judge_queue_length": queue_length
        },
        "database": {
            "total_users": total_users,
            "total_problems": total_problems,
            "total_submissions": total_submissions,
            "active_users_24h": active_users
        },
        "websocket": {
            "active_connections": ws_connections,
            "unique_users": ws_users,
            "total_messages_sent": ws_messages,
            "total_errors": ws_errors
        }
    }


# ================= PUBLIC STATISTICS =================
@app.get("/stats", tags=["Statistics"])
@limiter.limit("100/minute")
async def get_public_stats(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Get public statistics of the system (no authentication required).
    """
    # Count users (only active)
    total_users = await db.scalar(
        select(func.count()).select_from(User).where(User.is_active == True)
    ) or 0
    
    # Count public problems
    total_problems = await db.scalar(
        select(func.count()).select_from(Problem).where(
            Problem.is_public == True,
            Problem.is_deleted == False
        )
    ) or 0
    
    # Count submissions
    total_submissions = await db.scalar(select(func.count()).select_from(Submission)) or 0
    
    # Count accepted submissions (using Enum)
    accepted = await db.scalar(
        select(func.count()).select_from(Submission).where(Submission.status == SubmissionStatus.ACCEPTED)
    ) or 0
    
    # Calculate acceptance rate
    acceptance_rate = round((accepted / total_submissions * 100), 1) if total_submissions else 0
    
    # Get recent activity (last 7 days)
    week_ago = _utc_now() - timedelta(days=7)
    recent_submissions = await db.scalar(
        select(func.count()).select_from(Submission).where(Submission.submitted_at >= week_ago)
    ) or 0
    
    # Get top problems
    top_problems = await db.execute(
        select(
            Problem.id,
            Problem.title,
            func.count(Submission.id).label("submission_count")
        )
        .join(Submission, Problem.id == Submission.problem_id, isouter=True)
        .where(Problem.is_public == True)
        .group_by(Problem.id)
        .order_by(text("submission_count DESC"))
        .limit(5)
    )
    
    top_problems_list = [
        {"id": p[0], "title": p[1], "submissions": p[2]}
        for p in top_problems
    ]
    
    return {
        "total_users": total_users,
        "total_problems": total_problems,
        "total_submissions": total_submissions,
        "accepted_submissions": accepted,
        "acceptance_rate": acceptance_rate,
        "recent_submissions_7d": recent_submissions,
        "top_problems": top_problems_list,
        "timestamp": _utc_now().isoformat()
    }


# ================= REQUEST LOGGING MIDDLEWARE =================
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests with timing."""
    start_time = time.time()
    
    # Generate request ID
    request_id = request.headers.get("X-Request-ID", f"{int(time.time())}-{id(request)}")
    request.state.request_id = request_id
    
    response = await call_next(request)
    
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    response.headers["X-Request-ID"] = request_id
    
    # Log based on status code
    log_level = logging.INFO
    if response.status_code >= 500:
        log_level = logging.ERROR
    elif response.status_code >= 400:
        log_level = logging.WARNING
    
    logger.log(
        log_level,
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.2f}ms - "
        f"ID: {request_id}"
    )
    
    return response


# ================= STORE START TIME =================
app.state.start_time = time.time()


# ================= DEBUG ROUTES =================
def print_all_routes():
    """Print all registered routes for debugging."""
    print("\n" + "="*80)
    print("📋 ALL REGISTERED API ROUTES")
    print("="*80)
    for route in app.routes:
        if hasattr(route, "methods"):
            methods = ", ".join(route.methods) if route.methods else "ANY"
            path = getattr(route, "path", str(route))
            print(f"  {methods:12} {path}")
        elif hasattr(route, "path"):
            print(f"  {'WS':12} {route.path}")
    print("="*80)
    print(f"  Total routes: {len(app.routes)}")
    print("="*80 + "\n")


if settings.DEBUG:
    print_all_routes()


# ================= MAIN ENTRY POINT =================
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if not settings.DEBUG else "debug",
        access_log=True,
        proxy_headers=True,
        forwarded_allow_ips="*",
        timeout_keep_alive=65,  # WebSocket support
        ws_ping_interval=20,     # WebSocket ping interval
        ws_ping_timeout=30,      # WebSocket ping timeout
    )


print("=" * 60)
print("✅ MAIN APPLICATION LOADED SUCCESSFULLY")
print(f"   Environment: {'Development' if settings.DEBUG else 'Production'}")
print(f"   WebSocket:   /ws")
print(f"   API Docs:    /docs")
print("=" * 60)