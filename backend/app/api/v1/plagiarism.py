# backend/app/api/v1/plagiarism.py

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import selectinload
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta, timezone
import logging

from app.core.database import get_db, AsyncSessionLocal
from app.models.problem import Problem
from app.models.submission import Submission, SubmissionStatus
from app.models.user import User, UserRole
from app.models.plagiarism_report import PlagiarismReport
from app.api.deps import get_current_teacher, get_current_user, get_current_admin
from app.services.plagiarism_service import PlagiarismService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/plagiarism", tags=["Plagiarism"])


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ================= HELPER FUNCTIONS =================
def _get_risk_level(score: float) -> str:
    """Get risk level based on similarity score."""
    if score >= 0.85:
        return "very_high"
    if score >= 0.7:
        return "high"
    if score >= 0.5:
        return "medium"
    if score >= 0.3:
        return "low"
    return "none"


def _get_comparison_conclusion(ast_detections: int, text_detections: int, ast_only: int, text_only: int) -> str:
    """Generate conclusion for method comparison."""
    if ast_detections > text_detections:
        return "AST-based detection found more plagiarism cases than text-based, indicating it is more sensitive to structural similarities."
    elif text_detections > ast_detections:
        return "Text-based detection found more cases, but may include false positives from code formatting differences."
    else:
        return "Both methods detected similar numbers of cases, suggesting they complement each other well."


def _get_detailed_analysis(ast_sim: float, text_sim: float) -> str:
    """Generate detailed analysis for a pair comparison."""
    diff = abs(ast_sim - text_sim)
    
    if diff < 0.1:
        return "Both methods show similar similarity scores, indicating consistent detection."
    elif ast_sim > text_sim:
        return "AST similarity is higher, suggesting structural similarity despite text differences (e.g., variable renaming)."
    else:
        return "Text similarity is higher, suggesting direct copy-paste or minimal modifications."


def _get_dashboard_recommendation(high_risk: int, total: int) -> str:
    """Generate recommendation based on dashboard data."""
    if total == 0:
        return "No plagiarism detected in the selected period. Continue monitoring."
    
    rate = (high_risk / total * 100) if total else 0
    
    if rate > 30:
        return "High plagiarism rate detected. Consider reviewing problem difficulty and providing more guidance to students."
    elif rate > 15:
        return "Moderate plagiarism detected. Consider discussing academic integrity in class."
    else:
        return "Plagiarism levels are under control. Continue regular monitoring."


async def _get_weekly_plagiarism_trend(db: AsyncSession, days: int) -> List[Dict]:
    """Get weekly plagiarism trend data."""
    start_date = _utc_now() - timedelta(days=days)
    
    result = await db.execute(
        select(
            func.date_trunc('week', PlagiarismReport.detected_at).label("week"),
            func.count(PlagiarismReport.id).label("count"),
            func.avg(PlagiarismReport.similarity_score).label("avg_score")
        )
        .where(PlagiarismReport.detected_at >= start_date)
        .group_by("week")
        .order_by("week")
    )
    
    return [
        {
            "week": row.week.isoformat() if row.week else None,
            "plagiarism_count": row.count,
            "average_similarity": round(row.avg_score, 4) if row.avg_score else 0
        }
        for row in result
    ]


async def _run_plagiarism_detection_background(
    problem_id: int, 
    threshold: float,
    db_session_factory
):
    """
    Background task to run plagiarism detection.
    This is where the actual AST comparison happens.
    """
    logger.info(f"Running background plagiarism detection for problem {problem_id}")
    
    # ✅ SỬA: Dùng PlagiarismService thay vì ASTPlagiarismDetector
    detector = PlagiarismService(threshold=threshold)
    
    async with db_session_factory() as db:
        try:
            # Get all accepted submissions for this problem
            result = await db.execute(
                select(Submission)
                .where(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
            submissions = result.scalars().all()
            
            logger.info(f"Found {len(submissions)} submissions for problem {problem_id}")
            
            # Delete existing reports for this problem
            await db.execute(
                PlagiarismReport.__table__.delete().where(
                    PlagiarismReport.problem_id == problem_id
                )
            )
            
            new_reports = []
            
            # Compare each pair of submissions
            for i in range(len(submissions)):
                for j in range(i + 1, len(submissions)):
                    sub1 = submissions[i]
                    sub2 = submissions[j]
                    
                    # Skip if same user
                    if sub1.user_id == sub2.user_id:
                        continue
                    
                    # Calculate similarity using AST
                    similarity = detector.calculate_ast_similarity(sub1.code, sub2.code)
                    
                    if similarity >= threshold:
                        report = PlagiarismReport(
                            problem_id=problem_id,
                            submission_id_1=sub1.id,
                            submission_id_2=sub2.id,
                            user_id_1=sub1.user_id,
                            user_id_2=sub2.user_id,
                            similarity_score=similarity,
                            detected_at=_utc_now()
                        )
                        new_reports.append(report)
                        
                        logger.debug(f"Found plagiarism: {similarity:.2%} between submissions {sub1.id} and {sub2.id}")
            
            # Bulk insert new reports
            if new_reports:
                db.add_all(new_reports)
                await db.commit()
                logger.info(f"Created {len(new_reports)} plagiarism reports for problem {problem_id}")
            else:
                logger.info(f"No plagiarism detected for problem {problem_id}")
                
        except Exception as e:
            logger.error(f"Error in plagiarism detection: {str(e)}", exc_info=True)
            await db.rollback()


# ================= RUN PLAGIARISM DETECTION =================
@router.post("/detect/{problem_id}")
async def run_plagiarism_detection(
    problem_id: int,
    background_tasks: BackgroundTasks,
    threshold: float = Query(0.7, ge=0, le=1, description="Similarity threshold"),
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Run plagiarism detection for a specific problem."""
    logger.info(f"Teacher {current_user.id} triggering plagiarism detection for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    background_tasks.add_task(
        _run_plagiarism_detection_background,
        problem_id,
        threshold,
        AsyncSessionLocal
    )
    
    return {
        "message": f"Plagiarism detection started for problem {problem_id}",
        "problem_id": problem_id,
        "threshold": threshold,
        "status": "processing"
    }


# ================= RUN DETECTION WITH BODY =================
@router.post("/detect")
async def run_plagiarism_detection_with_body(
    request: dict,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Run plagiarism detection with problem_id in request body."""
    problem_id = request.get("problem_id")
    threshold = request.get("threshold", 0.7)
    
    if not problem_id:
        raise HTTPException(status_code=400, detail="problem_id is required")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    background_tasks.add_task(
        _run_plagiarism_detection_background,
        problem_id,
        threshold,
        AsyncSessionLocal
    )
    
    return {
        "message": f"Plagiarism detection started for problem {problem_id}",
        "task_id": f"plagiarism_{problem_id}_{_utc_now().timestamp()}",
        "problem_id": problem_id,
        "threshold": threshold,
        "status": "processing"
    }


# ================= GET PLAGIARISM REPORTS =================
@router.get("/reports/{problem_id}")
async def get_plagiarism_reports(
    problem_id: int,
    threshold: Optional[float] = Query(None, ge=0, le=1),
    min_score: Optional[float] = Query(None, ge=0, le=1),
    user_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get plagiarism reports for a problem with filtering."""
    logger.info(f"Teacher {current_user.id} fetching plagiarism reports for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    query = select(PlagiarismReport).where(PlagiarismReport.problem_id == problem_id)
    
    if threshold or min_score:
        score_filter = threshold if threshold else min_score
        query = query.where(PlagiarismReport.similarity_score >= score_filter)
    if user_id:
        query = query.where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            )
        )
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    
    query = query.order_by(desc(PlagiarismReport.similarity_score))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    reports = result.scalars().all()
    
    if not reports:
        return {
            "problem_id": problem_id,
            "problem_title": problem.title,
            "reports": [],
            "summary": {"total_reports": 0, "high_risk": 0, "medium_risk": 0, "low_risk": 0, "very_low": 0},
            "pagination": {"page": page, "page_size": page_size, "total": 0, "total_pages": 0}
        }
    
    # Get user info
    user_ids = set()
    for report in reports:
        user_ids.add(report.user_id_1)
        user_ids.add(report.user_id_2)
    
    users_result = await db.execute(
        select(User.id, User.username, User.full_name, User.email)
        .where(User.id.in_(user_ids))
    )
    user_map = {u[0]: {"username": u[1], "full_name": u[2], "email": u[3]} for u in users_result}
    
    reports_data = []
    high_risk = medium_risk = low_risk = very_low = 0
    
    for report in reports:
        score = float(report.similarity_score or 0)
        
        if score >= 0.7:
            high_risk += 1
        elif score >= 0.5:
            medium_risk += 1
        elif score >= 0.3:
            low_risk += 1
        else:
            very_low += 1
        
        user1 = user_map.get(report.user_id_1, {})
        user2 = user_map.get(report.user_id_2, {})
        
        reports_data.append({
            "id": report.id,
            "submission_id_1": report.submission_id_1,
            "submission_id_2": report.submission_id_2,
            "username_1": user1.get("username", "Unknown"),
            "username_2": user2.get("username", "Unknown"),
            "similarity_score": round(score, 4),
            "similarity_percentage": round(score * 100, 2),
            "risk_level": _get_risk_level(score),
            "detected_at": report.detected_at.isoformat() if report.detected_at else None,
        })
    
    total_pages = (total + page_size - 1) // page_size if total else 0
    
    return {
        "problem_id": problem_id,
        "problem_title": problem.title,
        "reports": reports_data,
        "summary": {
            "total_reports": len(reports_data),
            "high_risk": high_risk,
            "medium_risk": medium_risk,
            "low_risk": low_risk,
            "very_low": very_low
        },
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages
        }
    }


# ================= COMPARE TWO SUBMISSIONS =================
@router.post("/compare")
async def compare_two_submissions(
    submission_id_1: int = Query(...),
    submission_id_2: int = Query(...),
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Compare two specific submissions using both AST and text-based methods."""
    logger.info(f"Teacher {current_user.id} comparing submissions {submission_id_1} and {submission_id_2}")
    
    sub1 = await db.get(Submission, submission_id_1)
    sub2 = await db.get(Submission, submission_id_2)
    
    if not sub1 or not sub2:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # ✅ SỬA: Dùng PlagiarismService
    detector = PlagiarismService()
    
    ast_similarity = detector.calculate_ast_similarity(sub1.code, sub2.code)
    text_similarity = detector.calculate_text_similarity(sub1.code, sub2.code)
    
    user1 = await db.get(User, sub1.user_id)
    user2 = await db.get(User, sub2.user_id)
    
    return {
        "submission_1": {
            "id": sub1.id,
            "username": user1.username if user1 else "Unknown",
            "status": sub1.status.value if sub1.status else None,
        },
        "submission_2": {
            "id": sub2.id,
            "username": user2.username if user2 else "Unknown",
            "status": sub2.status.value if sub2.status else None,
        },
        "similarity_scores": {
            "ast_based": round(ast_similarity, 4),
            "ast_percentage": round(ast_similarity * 100, 2),
            "text_based": round(text_similarity, 4),
            "text_percentage": round(text_similarity * 100, 2),
            "overall_risk": _get_risk_level(max(ast_similarity, text_similarity))
        },
        "analysis": _get_detailed_analysis(ast_similarity, text_similarity)
    }


print("=" * 60)
print("✅ PLAGIARISM ROUTER LOADED SUCCESSFULLY")
print("=" * 60)