# backend/app/api/v1/admin.py (phiên bản sửa lỗi)

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, case, and_, or_
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import psutil
import docker
import logging
import json
import os
from pathlib import Path

from app.core.database import get_db
from app.api.deps import get_current_admin
from app.models.user import User, UserRole
from app.models.problem import Problem
from app.models.submission import Submission, SubmissionStatus
from app.models.plagiarism_report import PlagiarismReport

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


# ================= HEALTH CHECK =================
@router.get("/health")
async def admin_health(
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Comprehensive health check for all system components."""
    logger.info(f"Admin {current_user.username} requested health check")
    
    # Database check
    try:
        await db.execute(select(1))
        db_status = "connected"
        db_latency = "normal"
    except Exception as e:
        db_status = "disconnected"
        db_latency = str(e)
    
    # Docker check
    try:
        client = docker.from_env()
        client.ping()
        containers = client.containers.list(filters={"label": "judge-worker"})
        docker_status = "running"
        worker_count = len(containers)
    except Exception as e:
        docker_status = "error"
        worker_count = 0
    
    return {
        "status": "healthy" if db_status == "connected" and docker_status == "running" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "api": "online",
            "database": {"status": db_status, "latency": db_latency},
            "docker": {"status": docker_status, "workers": worker_count}
        }
    }


# ================= SYSTEM STATISTICS =================
# backend/app/api/v1/admin.py (phần cần thay thế)

@router.get("/stats")
async def admin_stats(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Comprehensive system statistics including plagiarism metrics."""
    logger.info(f"Admin {current_user.username} requested system stats")
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    try:
        # ===== 1. USER STATS (1 query thay vì 5 queries) =====
        user_stats = await db.execute(
            select(
                func.count(User.id).label("total_users"),
                func.sum(case((User.role == UserRole.STUDENT, 1), else_=0)).label("students"),
                func.sum(case((User.role == UserRole.TEACHER, 1), else_=0)).label("teachers"),
                func.sum(case((User.role == UserRole.ADMIN, 1), else_=0)).label("admins"),
                func.sum(case(
                    (and_(User.role == UserRole.TEACHER, User.is_verified == False, User.is_active == False), 1), 
                    else_=0
                )).label("pending_teachers")
            )
        )
        users = user_stats.one()
        
        # ===== 2. SUBMISSION STATS (2 queries) =====
        # Tổng submissions và submissions trong period
        submission_counts = await db.execute(
            select(
                func.count(Submission.id).label("total"),
                func.sum(case((Submission.submitted_at >= start_date, 1), else_=0)).label("period")
            )
        )
        submissions = submission_counts.one()
        
        # Accepted submissions
        accepted = await db.scalar(
            select(func.count(Submission.id)).where(Submission.status == SubmissionStatus.ACCEPTED)
        ) or 0
        
        # ===== 3. PLAGIARISM STATS (1 query thay vì 4 queries) =====
        plagiarism_stats = await db.execute(
            select(
                func.count(PlagiarismReport.id).label("total"),
                func.sum(case((PlagiarismReport.similarity_score >= 0.7, 1), else_=0)).label("high_risk"),
                func.sum(case(
                    (and_(PlagiarismReport.similarity_score >= 0.5, PlagiarismReport.similarity_score < 0.7), 1), 
                    else_=0
                )).label("medium_risk"),
                func.count(func.distinct(PlagiarismReport.user_id_1)).label("students_flagged")
            )
        )
        plagiarism = plagiarism_stats.one()
        
        # ===== 4. TOP PROBLEMS (1 query) =====
        top_problems_result = await db.execute(
            select(
                Problem.id, Problem.title, 
                func.count(PlagiarismReport.id).label("count")
            )
            .join(PlagiarismReport, Problem.id == PlagiarismReport.problem_id)
            .group_by(Problem.id, Problem.title)
            .order_by(desc("count"))
            .limit(5)
        )
        
        # ===== 5. ACTIVE USERS (1 query) =====
        active_users = await db.scalar(
            select(func.count(func.distinct(Submission.user_id)))
            .where(Submission.submitted_at >= start_date)
        ) or 0
        
        # Tính toán các giá trị
        total_submissions_val = submissions.total or 0
        accepted_val = accepted or 0
        acceptance_rate = round((accepted_val / total_submissions_val * 100), 1) if total_submissions_val else 0
        
        total_plagiarism = plagiarism.total or 0
        high_risk = plagiarism.high_risk or 0
        medium_risk = plagiarism.medium_risk or 0
        low_risk = total_plagiarism - high_risk - medium_risk
        
        top_problems = [
            {"problem_id": row.id, "title": row.title, "reports": row.count}
            for row in top_problems_result
        ]
        
        # ✅ SỬA LỖI: dùng f-string đúng cách
        return {
            "period_days": days,
            "users": {
                "total": users.total_users or 0,
                "students": users.students or 0,
                "teachers": users.teachers or 0,
                "admins": users.admins or 0,
                "pending_teachers": users.pending_teachers or 0,
                "active_users_last_{}_days".format(days): active_users
            },
            "problems": {
                "total": await db.scalar(select(func.count(Problem.id))) or 0,
            },
            "submissions": {
                "total": total_submissions_val,
                "accepted": accepted_val,
                "acceptance_rate": acceptance_rate,
                "last_{}_days".format(days): submissions.period or 0
            },
            "plagiarism": {
                "total_reports": total_plagiarism,
                "high_risk": high_risk,
                "medium_risk": medium_risk,
                "low_risk": low_risk,
                "students_flagged": plagiarism.students_flagged or 0,
                "top_problems": top_problems,
                "plagiarism_rate": round((total_plagiarism / total_submissions_val * 100), 2) if total_submissions_val else 0
            }
        }
    except Exception as e:
        logger.error(f"Error getting admin stats: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
# ================= TOP USERS =================
@router.get("/stats/top-users")
async def top_users_stats(
    limit: int = Query(10, ge=1, le=50),
    sort_by: str = Query("submissions", description="submissions, solved, plagiarism"),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get top users by submissions, solved problems, or plagiarism."""
    logger.info(f"Admin {current_user.username} requested top users sorted by {sort_by}")
    
    try:
        if sort_by == "plagiarism":
            result = await db.execute(
                select(
                    User.id, User.username, User.full_name,
                    func.count(PlagiarismReport.id).label("plagiarism_count"),
                    func.avg(PlagiarismReport.similarity_score).label("avg_score")
                )
                .join(PlagiarismReport, 
                      or_(PlagiarismReport.user_id_1 == User.id, PlagiarismReport.user_id_2 == User.id),
                      isouter=True)
                .where(User.role == UserRole.STUDENT)
                .group_by(User.id)
                .order_by(desc("plagiarism_count"))
                .limit(limit)
            )
            return [
                {
                    "id": row.id, "username": row.username, "full_name": row.full_name,
                    "plagiarism_flags": row.plagiarism_count or 0,
                    "average_similarity": round(row.avg_score, 2) if row.avg_score else 0,
                    "risk_level": _get_risk_level(row.avg_score) if row.avg_score else "none"
                }
                for row in result
            ]
        else:
            order_col = desc('submission_count') if sort_by == "submissions" else desc('solved_count')
            result = await db.execute(
                select(
                    User.id, User.username, User.full_name, User.role,
                    func.count(Submission.id).label('submission_count'),
                    func.sum(case((Submission.status == SubmissionStatus.ACCEPTED, 1), else_=0)).label('solved_count')
                )
                .join(Submission, User.id == Submission.user_id, isouter=True)
                .group_by(User.id)
                .order_by(order_col)
                .limit(limit)
            )
            return [
                {
                    "id": row.id, "username": row.username, "full_name": row.full_name,
                    "role": row.role.value if row.role else "unknown",
                    "submission_count": row.submission_count or 0,
                    "solved_count": row.solved_count or 0,
                    "acceptance_rate": round((row.solved_count / row.submission_count * 100), 1) if row.submission_count else 0
                }
                for row in result
            ]
    except Exception as e:
        logger.error(f"Error getting top users: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ================= PENDING TEACHER APPROVALS =================
@router.get("/pending-teachers")
async def get_pending_teachers(
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get list of teacher accounts pending approval."""
    result = await db.execute(
        select(User)
        .where(User.role == UserRole.TEACHER, User.is_verified == False, User.is_active == False)
        .order_by(User.created_at.desc())
    )
    pending_teachers = result.scalars().all()
    
    return {
        "total": len(pending_teachers),
        "teachers": [
            {
                "id": t.id, "username": t.username, "email": t.email,
                "full_name": t.full_name, "created_at": t.created_at.isoformat() if t.created_at else None,
                "created_ip": t.created_ip
            }
            for t in pending_teachers
        ]
    }


@router.post("/approve-teacher/{user_id}")
async def approve_teacher(
    user_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Approve a teacher account."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.TEACHER:
        raise HTTPException(status_code=400, detail="User is not a teacher")
    if user.is_verified and user.is_active:
        raise HTTPException(status_code=400, detail="Teacher already approved")
    
    user.is_verified = True
    user.is_active = True
    user.verified_by = current_user.id
    user.verified_at = datetime.utcnow()
    
    await db.commit()
    return {"message": f"Teacher {user.username} has been approved", "user_id": user.id}


@router.delete("/reject-teacher/{user_id}")
async def reject_teacher(
    user_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Reject and delete a pending teacher account."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.TEACHER:
        raise HTTPException(status_code=400, detail="User is not a teacher")
    if user.is_verified:
        raise HTTPException(status_code=400, detail="Cannot reject already approved teacher")
    
    await db.delete(user)
    await db.commit()
    return {"message": f"Teacher {user.username} has been rejected"}


# ================= SYSTEM RESOURCES =================
@router.get("/resources")
async def server_resources(current_user: User = Depends(get_current_admin)):
    """Get server resource usage statistics."""
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    cpu_count = psutil.cpu_count()
    cpu_freq = psutil.cpu_freq()
    load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "cpu": {
            "percent": cpu_percent, "cores": cpu_count,
            "frequency_mhz": cpu_freq.current if cpu_freq else None,
            "load_average": list(load_avg) if load_avg else None
        },
        "memory": {
            "total_mb": round(memory.total / (1024 * 1024), 0),
            "available_mb": round(memory.available / (1024 * 1024), 0),
            "used_mb": round(memory.used / (1024 * 1024), 0),
            "percent": memory.percent
        },
        "disk": {
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "used_gb": round(disk.used / (1024 ** 3), 2),
            "free_gb": round(disk.free / (1024 ** 3), 2),
            "percent": disk.percent
        }
    }


# ================= SYSTEM LOGS =================
@router.get("/logs")
async def view_system_logs(
    level: str = Query("INFO"),
    lines: int = Query(100, ge=10, le=1000),
    current_user: User = Depends(get_current_admin)
):
    """View recent system logs."""
    log_file = Path("app.log")
    if not log_file.exists():
        return {"logs": [], "message": "Log file not found"}
    
    with open(log_file, 'r') as f:
        all_lines = f.readlines()
    
    filtered_lines = [line.strip() for line in all_lines[-lines*2:] if level.upper() in line or level == "ALL"]
    
    return {
        "logs": filtered_lines[-lines:],
        "total_lines": len(filtered_lines),
        "showing": min(lines, len(filtered_lines))
    }


# ================= BACKUP =================
@router.post("/backup")
async def create_backup(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_admin)
):
    """Create a database backup."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"backup_{timestamp}.json"
    backup_dir = Path("backups")
    backup_dir.mkdir(exist_ok=True)
    filepath = backup_dir / filename
    
    def backup_task():
        try:
            backup_data = {
                "metadata": {
                    "created_at": datetime.utcnow().isoformat(),
                    "created_by": current_user.username,
                    "version": "1.0"
                }
            }
            with open(filepath, 'w') as f:
                json.dump(backup_data, f, indent=2)
            
            import gzip
            with open(filepath, 'rb') as f_in:
                with gzip.open(f"{filepath}.gz", 'wb') as f_out:
                    f_out.writelines(f_in)
            os.remove(filepath)
            
            backups = sorted(backup_dir.glob("backup_*.json.gz"))
            for old_backup in backups[:-10]:
                old_backup.unlink()
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}")
    
    background_tasks.add_task(backup_task)
    return {"message": "Backup started", "filename": f"{filename}.gz"}


@router.get("/backups")
async def list_backups(current_user: User = Depends(get_current_admin)):
    """List available backups."""
    backup_dir = Path("backups")
    if not backup_dir.exists():
        return {"backups": []}
    
    backups = []
    for backup_file in sorted(backup_dir.glob("backup_*.json.gz"), reverse=True):
        stat = backup_file.stat()
        backups.append({
            "filename": backup_file.name,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat()
        })
    return {"backups": backups, "total": len(backups)}


# ================= PLAGIARISM OVERVIEW =================
@router.get("/plagiarism-overview")
async def get_plagiarism_overview(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Admin overview of plagiarism across the system."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    daily_trend = await db.execute(
        select(
            func.date(PlagiarismReport.detected_at).label("date"),
            func.count(PlagiarismReport.id).label("count"),
            func.avg(PlagiarismReport.similarity_score).label("avg_score")
        )
        .where(PlagiarismReport.detected_at >= start_date)
        .group_by(func.date(PlagiarismReport.detected_at))
        .order_by("date")
    )
    
    top_problems_result = await db.execute(
        select(Problem.id, Problem.title, func.count(PlagiarismReport.id).label("count"))
        .join(PlagiarismReport, Problem.id == PlagiarismReport.problem_id)
        .group_by(Problem.id, Problem.title)
        .order_by(desc("count"))
        .limit(10)
    )
    top_problems = list(top_problems_result)
    
    repeat_offenders_result = await db.execute(
        select(
            User.id, User.username, User.full_name,
            func.count(PlagiarismReport.id).label("flag_count"),
            func.avg(PlagiarismReport.similarity_score).label("avg_score")
        )
        .join(PlagiarismReport, or_(PlagiarismReport.user_id_1 == User.id, PlagiarismReport.user_id_2 == User.id))
        .where(User.role == UserRole.STUDENT)
        .group_by(User.id)
        .having(func.count(PlagiarismReport.id) > 3)
        .order_by(desc("flag_count"))
    )
    repeat_offenders = list(repeat_offenders_result)
    
    return {
        "period_days": days,
        "daily_trend": [
            {"date": str(row.date), "count": row.count, "avg_score": round(row.avg_score, 2) if row.avg_score else 0}
            for row in daily_trend
        ],
        "top_plagiarized_problems": [
            {"problem_id": row.id, "title": row.title, "reports": row.count}
            for row in top_problems
        ],
        "repeat_offenders": [
            {
                "user_id": row.id, "username": row.username, "full_name": row.full_name,
                "plagiarism_flags": row.flag_count,
                "average_similarity": round(row.avg_score, 2) if row.avg_score else 0
            }
            for row in repeat_offenders
        ],
        "recommendations": _get_recommendations(repeat_offenders, top_problems)
    }


# ================= HELPER FUNCTIONS =================
def _get_risk_level(avg_score: Optional[float]) -> str:
    if not avg_score:
        return "none"
    if avg_score >= 0.7:
        return "high"
    if avg_score >= 0.5:
        return "medium"
    if avg_score >= 0.3:
        return "low"
    return "very_low"


def _get_recommendations(repeat_offenders: list, top_problems: list) -> List[str]:
    """Generate recommendations based on plagiarism data."""
    recommendations = []
    if len(repeat_offenders) > 5:
        recommendations.append("Multiple repeat offenders detected. Consider academic integrity intervention.")
    if top_problems and len(top_problems) > 0 and top_problems[0].count > 10:
        recommendations.append(f"Problem '{top_problems[0].title}' has high plagiarism rate.")
    if not recommendations:
        recommendations.append("Plagiarism levels are within acceptable range.")
    return recommendations