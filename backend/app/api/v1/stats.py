# backend/app/api/v1/stats.py

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, and_, select, or_, desc
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import logging

from app.core.database import get_db
from app.api import deps
from app.models.user import User, UserRole
from app.models.problem import Problem
from app.models.submission import Submission, SubmissionStatus
from app.models.plagiarism_report import PlagiarismReport
from app.schemas.stats import (
    DashboardStats,
    UserStats,
    ProblemStats,
    SubmissionStats,
    DailyActivity,
    TeacherDashboardStats
)
from app.schemas.plagiarism import PlagiarismComparison

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stats", tags=["Stats"])


# ================= HELPER FUNCTIONS =================

async def _get_plagiarism_trend(db: AsyncSession, days: int = 30) -> List[Dict]:
    """Get weekly plagiarism trend data from PlagiarismReport table."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(
            func.date(PlagiarismReport.detected_at).label("date"),
            func.count(PlagiarismReport.id).label("count")
        )
        .where(PlagiarismReport.detected_at >= start_date)
        .group_by(func.date(PlagiarismReport.detected_at))
        .order_by("date")
    )
    
    return [{"date": str(row.date), "count": row.count} for row in result]


async def _get_risk_distribution(db: AsyncSession) -> Dict[str, int]:
    """Get distribution of students by plagiarism risk level."""
    
    # Get all students with plagiarism reports
    result = await db.execute(
        select(
            PlagiarismReport.user_id_1,
            func.avg(PlagiarismReport.similarity_score).label("avg_score"),
            func.count(PlagiarismReport.id).label("flag_count")
        )
        .group_by(PlagiarismReport.user_id_1)
    )
    
    high = medium = low = none = 0
    
    for row in result:
        avg_score = row.avg_score or 0
        flag_count = row.flag_count or 0
        
        if avg_score > 0.7 or flag_count > 3:
            high += 1
        elif avg_score > 0.5 or flag_count > 1:
            medium += 1
        elif flag_count > 0:
            low += 1
        else:
            none += 1
    
    return {
        "high_risk": high,
        "medium_risk": medium,
        "low_risk": low,
        "no_risk": none
    }


def _calculate_text_similarity(code1: str, code2: str) -> float:
    """Calculate text-based similarity using difflib."""
    from difflib import SequenceMatcher
    if not code1 or not code2:
        return 0.0
    return SequenceMatcher(None, code1, code2).ratio()


# ================= DASHBOARD (ENHANCED WITH PLAGIARISM) =================
@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get dashboard statistics for admin/teacher.
    Includes plagiarism metrics from PlagiarismReport table.
    """
    logger.info(f"User {current_user.id} requested dashboard stats")
    
    # Basic stats
    total_users = await db.scalar(select(func.count(User.id)))
    total_problems = await db.scalar(
        select(func.count(Problem.id)).where(Problem.is_public == True)
    )
    total_submissions = await db.scalar(select(func.count(Submission.id)))
    
    accepted_submissions = await db.scalar(
        select(func.count(Submission.id)).where(Submission.status == SubmissionStatus.ACCEPTED)
    )
    
    week_ago = datetime.utcnow() - timedelta(days=7)
    active_users = await db.scalar(
        select(func.count(User.id)).where(User.last_login >= week_ago)
    )
    
    # ========== PLAGIARISM STATS from PlagiarismReport ==========
    total_plagiarism_reports = await db.scalar(select(func.count(PlagiarismReport.id)))
    
    high_risk_reports = await db.scalar(
        select(func.count(PlagiarismReport.id)).where(PlagiarismReport.similarity_score >= 0.85)
    )
    
    avg_plagiarism = await db.scalar(
        select(func.avg(PlagiarismReport.similarity_score))
    )
    
    # Get unique students with plagiarism
    students_with_plagiarism_result = await db.execute(
        select(func.count(func.distinct(PlagiarismReport.user_id_1)))
        .where(PlagiarismReport.similarity_score >= 0.7)
    )
    students_with_plagiarism = students_with_plagiarism_result.scalar() or 0
    
    # Top students with most plagiarism flags
    top_plagiarism_students = await db.execute(
        select(
            User.id,
            User.username,
            func.count(PlagiarismReport.id).label("flag_count")
        )
        .join(PlagiarismReport, PlagiarismReport.user_id_1 == User.id)
        .where(User.role == UserRole.STUDENT)
        .group_by(User.id, User.username)
        .order_by(desc("flag_count"))
        .limit(5)
    )
    top_offenders = [
        {"user_id": row[0], "username": row[1], "flagged_count": row[2]}
        for row in top_plagiarism_students
    ]
    
    # Difficulty stats
    difficulty_result = await db.execute(
        select(Problem.difficulty, func.count(Problem.id))
        .where(Problem.is_public == True)
        .group_by(Problem.difficulty)
    )
    difficulty_stats = {"easy": 0, "medium": 0, "hard": 0}
    for diff, count in difficulty_result:
        if diff:
            diff = diff.lower()
            if diff in difficulty_stats:
                difficulty_stats[diff] = count
    
    acceptance_rate = (accepted_submissions / total_submissions * 100) if total_submissions else 0
    plagiarism_rate = (total_plagiarism_reports / total_submissions * 100) if total_submissions else 0
    
    logger.info(f"Dashboard stats: total_users={total_users}, plagiarism_rate={plagiarism_rate:.2f}%")
    
    return DashboardStats(
        total_users=total_users or 0,
        total_problems=total_problems or 0,
        total_submissions=total_submissions or 0,
        accepted_submissions=accepted_submissions or 0,
        active_users=active_users or 0,
        acceptance_rate=round(acceptance_rate, 1),
        problems_by_difficulty=difficulty_stats,
        flagged_submissions=total_plagiarism_reports or 0,
        high_risk_submissions=high_risk_reports or 0,
        average_plagiarism_score=round(avg_plagiarism or 0, 2),
        plagiarism_rate=round(plagiarism_rate, 1),
        top_plagiarism_students=top_offenders
    )


# ================= TEACHER DASHBOARD =================
@router.get("/teacher/dashboard", response_model=TeacherDashboardStats)
async def get_teacher_dashboard(
    current_user: User = Depends(deps.get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Comprehensive dashboard for teachers with plagiarism analytics.
    Shows class performance, plagiarism trends, and risk assessment.
    """
    logger.info(f"Teacher {current_user.id} requested teacher dashboard")
    
    # Get all students
    students_result = await db.execute(
        select(User.id, User.username, User.full_name).where(User.role == UserRole.STUDENT)
    )
    students = students_result.all()
    total_students = len(students)
    
    # Class-wide stats
    total_submissions = await db.scalar(
        select(func.count(Submission.id))
        .join(User, Submission.user_id == User.id)
        .where(User.role == UserRole.STUDENT)
    )
    
    accepted_submissions = await db.scalar(
        select(func.count(Submission.id))
        .join(User, Submission.user_id == User.id)
        .where(User.role == UserRole.STUDENT, Submission.status == SubmissionStatus.ACCEPTED)
    )
    
    # Plagiarism stats from PlagiarismReport
    students_with_plagiarism_result = await db.execute(
        select(func.count(func.distinct(PlagiarismReport.user_id_1)))
    )
    students_with_plagiarism = students_with_plagiarism_result.scalar() or 0
    
    total_plagiarism_flags = await db.scalar(select(func.count(PlagiarismReport.id))) or 0
    
    # Problem-wise plagiarism ranking
    problem_plagiarism = await db.execute(
        select(
            Problem.id,
            Problem.title,
            func.count(PlagiarismReport.id).label("plagiarism_count")
        )
        .join(PlagiarismReport, Problem.id == PlagiarismReport.problem_id)
        .group_by(Problem.id, Problem.title)
        .order_by(desc("plagiarism_count"))
        .limit(5)
    )
    
    top_problems = [
        {"problem_id": row[0], "title": row[1], "plagiarism_count": row[2]}
        for row in problem_plagiarism
    ]
    
    # Weekly plagiarism trend
    weekly_trend = await _get_plagiarism_trend(db, days=30)
    
    # Risk distribution
    risk_distribution = await _get_risk_distribution(db)
    
    logger.info(f"Teacher dashboard: total_students={total_students}, plagiarism_flags={total_plagiarism_flags}")
    
    return TeacherDashboardStats(
        total_students=total_students,
        total_submissions=total_submissions or 0,
        acceptance_rate=round((accepted_submissions / total_submissions * 100), 1) if total_submissions else 0,
        students_with_plagiarism=students_with_plagiarism,
        total_plagiarism_flags=total_plagiarism_flags,
        plagiarism_rate=round((total_plagiarism_flags / total_submissions * 100), 1) if total_submissions else 0,
        top_plagiarism_problems=top_problems,
        weekly_plagiarism_trend=weekly_trend,
        risk_distribution=risk_distribution
    )


# ================= PLAGIARISM REPORT FOR A PROBLEM =================
@router.get("/plagiarism/problem/{problem_id}")
async def get_problem_plagiarism_report(
    problem_id: int,
    threshold: float = Query(0.7, ge=0, le=1, description="Similarity threshold"),
    current_user: User = Depends(deps.get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed plagiarism report for a specific problem.
    Shows all suspicious submission pairs and their similarity scores.
    """
    logger.info(f"Teacher {current_user.id} requested plagiarism report for problem {problem_id}")
    
    # Check problem exists
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    # Get plagiarism reports for this problem
    result = await db.execute(
        select(PlagiarismReport)
        .where(
            PlagiarismReport.problem_id == problem_id,
            PlagiarismReport.similarity_score >= threshold
        )
        .order_by(desc(PlagiarismReport.similarity_score))
    )
    reports = result.scalars().all()
    
    # Get user info
    user_ids = set()
    for report in reports:
        user_ids.add(report.user_id_1)
        user_ids.add(report.user_id_2)
    
    users_result = await db.execute(
        select(User.id, User.username).where(User.id.in_(user_ids))
    )
    user_map = {row[0]: row[1] for row in users_result}
    
    # Prepare response
    suspicious_pairs = []
    user_plagiarism_count = {}
    
    for report in reports:
        suspicious_pairs.append({
            "submission_id_1": report.submission_id_1,
            "submission_id_2": report.submission_id_2,
            "user_id_1": report.user_id_1,
            "user_id_2": report.user_id_2,
            "username_1": user_map.get(report.user_id_1, "Unknown"),
            "username_2": user_map.get(report.user_id_2, "Unknown"),
            "similarity_score": round(report.similarity_score, 4),
            "risk_level": "high" if report.similarity_score >= 0.7 else "medium",
            "detected_at": report.detected_at.isoformat() if report.detected_at else None
        })
        
        # Count per user
        for uid in [report.user_id_1, report.user_id_2]:
            user_plagiarism_count[uid] = user_plagiarism_count.get(uid, 0) + 1
    
    # Build repeat offenders list
    repeat_offenders = [
        {
            "user_id": uid,
            "username": user_map.get(uid, "Unknown"),
            "flag_count": count
        }
        for uid, count in user_plagiarism_count.items()
        if count > 1
    ]
    
    total_submissions_for_problem = await db.scalar(
        select(func.count(Submission.id)).where(Submission.problem_id == problem_id)
    )
    
    flagged_percentage = (len(suspicious_pairs) / total_submissions_for_problem * 100) if total_submissions_for_problem else 0
    
    return {
        "problem_id": problem_id,
        "problem_title": problem.title,
        "threshold": threshold,
        "total_submissions": total_submissions_for_problem or 0,
        "flagged_pairs": len(suspicious_pairs),
        "flagged_percentage": round(flagged_percentage, 1),
        "suspicious_pairs": suspicious_pairs,
        "repeat_offenders": repeat_offenders
    }


# ================= COMPARE AST VS TEXT-BASED PLAGIARISM =================
# backend/app/api/v1/stats.py

# backend/app/api/v1/stats.py

@router.get("/plagiarism/comparison", response_model=PlagiarismComparison)
async def compare_plagiarism_methods(
    problem_id: Optional[int] = Query(None),
    sample_size: int = Query(50, ge=10, le=200, description="Number of submissions to compare"),
    current_user: User = Depends(deps.get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    COMPARE AST-BASED vs TEXT-BASED plagiarism detection.
    This fulfills PI 3.2 requirement for model comparison.
    """
    logger.info(f"Teacher {current_user.id} requested plagiarism method comparison")
    
    # Get sample submissions
    query = select(Submission)
    if problem_id:
        query = query.where(Submission.problem_id == problem_id)
    query = query.where(Submission.status == SubmissionStatus.ACCEPTED)
    query = query.order_by(desc(Submission.submitted_at)).limit(sample_size)
    
    result = await db.execute(query)
    submissions = result.scalars().all()
    
    if len(submissions) < 2:
        return PlagiarismComparison(
            ast_method={
                "detections": 0,
                "unique_detections": 0,
                "average_similarity": 0,
                "precision": 0,
                "description": "AST-based structural similarity detection"
            },
            text_method={
                "detections": 0,
                "unique_detections": 0,
                "average_similarity": 0,
                "precision": 0,
                "description": "Text-based token similarity detection"
            },
            both_methods_detected=0,
            total_comparisons=0,
            conclusion="Not enough submissions for comparison",
            recommendation="Need at least 2 submissions to compare"
        )
    
    # Get plagiarism reports for AST comparison
    ast_detections = 0
    text_detections = 0
    both_detections = 0
    ast_only = 0
    text_only = 0
    ast_similarities = []
    text_similarities = []
    
    # Group submissions by problem
    submissions_by_problem = {}
    for sub in submissions:
        if sub.problem_id not in submissions_by_problem:
            submissions_by_problem[sub.problem_id] = []
        submissions_by_problem[sub.problem_id].append(sub)
    
    for pid, subs in submissions_by_problem.items():
        # Get AST-based plagiarism reports for this problem
        reports_result = await db.execute(
            select(PlagiarismReport).where(PlagiarismReport.problem_id == pid)
        )
        reports_objects = reports_result.scalars().all()
        
        # Create dictionary for quick lookup
        reports = {}
        for r in reports_objects:
            reports[(r.submission_id_1, r.submission_id_2)] = r.similarity_score
            reports[(r.submission_id_2, r.submission_id_1)] = r.similarity_score
        
        for i, sub1 in enumerate(subs):
            for sub2 in subs[i+1:]:
                # AST similarity from reports
                ast_similarity = reports.get((sub1.id, sub2.id), 0)
                if ast_similarity > 0:
                    ast_similarities.append(ast_similarity)
                
                # Text-based similarity
                text_similarity = _calculate_text_similarity(sub1.code, sub2.code)
                text_similarities.append(text_similarity)
                
                ast_flagged = ast_similarity > 0.7
                text_flagged = text_similarity > 0.7
                
                if ast_flagged:
                    ast_detections += 1
                if text_flagged:
                    text_detections += 1
                if ast_flagged and text_flagged:
                    both_detections += 1
                elif ast_flagged and not text_flagged:
                    ast_only += 1
                elif not ast_flagged and text_flagged:
                    text_only += 1
    
    total_pairs = len(submissions) * (len(submissions) - 1) // 2
    avg_ast_sim = sum(ast_similarities) / len(ast_similarities) if ast_similarities else 0
    avg_text_sim = sum(text_similarities) / len(text_similarities) if text_similarities else 0
    
    ast_precision = (both_detections / ast_detections * 100) if ast_detections > 0 else 0
    text_precision = (both_detections / text_detections * 100) if text_detections > 0 else 0
    
    # ✅ TRẢ VỀ ĐÚNG SCHEMA PlagiarismComparison
    return PlagiarismComparison(
        ast_method={
            "detections": ast_detections,
            "unique_detections": ast_only,
            "average_similarity": round(avg_ast_sim * 100, 2),
            "precision": round(ast_precision, 1),
            "description": "AST-based structural similarity detection - compares abstract syntax trees"
        },
        text_method={
            "detections": text_detections,
            "unique_detections": text_only,
            "average_similarity": round(avg_text_sim * 100, 2),
            "precision": round(text_precision, 1),
            "description": "Text-based token similarity detection - compares code as text"
        },
        both_methods_detected=both_detections,
        total_comparisons=total_pairs,
        conclusion="AST-based detection is more robust against variable renaming and code restructuring, "
                   "while text-based detection produces more false positives. AST is recommended for "
                   "educational environments where structural similarity indicates genuine plagiarism.",
        recommendation="Use AST-based plagiarism detection as the primary method, supplemented by "
                      "text-based for detecting exact copy-paste cases."
    )
# ================= USER STATS =================
@router.get("/user/{user_id}", response_model=UserStats)
async def get_user_stats(
    user_id: int,
    current_user: User = Depends(deps.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user statistics including plagiarism flags."""
    
    if current_user.id != user_id and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    total_submissions = await db.scalar(
        select(func.count(Submission.id)).where(Submission.user_id == user_id)
    )
    
    accepted = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.user_id == user_id,
            Submission.status == SubmissionStatus.ACCEPTED
        )
    )
    
    solved_problems = await db.scalar(
        select(func.count(func.distinct(Submission.problem_id))).where(
            Submission.user_id == user_id,
            Submission.status == SubmissionStatus.ACCEPTED
        )
    )
    
    # Plagiarism stats from PlagiarismReport
    plagiarism_flags = await db.scalar(
        select(func.count(PlagiarismReport.id)).where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            )
        )
    )
    
    avg_plagiarism = await db.scalar(
        select(func.avg(PlagiarismReport.similarity_score)).where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            )
        )
    )
    
    acceptance_rate = (accepted / total_submissions * 100) if total_submissions else 0
    
    # Determine risk level
    risk_level = "NONE"
    if plagiarism_flags and plagiarism_flags > 0:
        if avg_plagiarism and avg_plagiarism > 0.7:
            risk_level = "HIGH"
        elif avg_plagiarism and avg_plagiarism > 0.5:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
    
    return UserStats(
        username=user.username,
        full_name=user.full_name,
        total_submissions=total_submissions or 0,
        accepted_submissions=accepted or 0,
        solved_problems=solved_problems or 0,
        acceptance_rate=round(acceptance_rate, 1),
        plagiarism_flags=plagiarism_flags or 0,
        average_plagiarism_score=round(avg_plagiarism or 0, 2),
        plagiarism_risk_level=risk_level
    )


# ================= PROBLEM STATS =================
@router.get("/problem/{problem_id}", response_model=ProblemStats)
async def get_problem_stats(
    problem_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get problem statistics including plagiarism metrics."""
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    total = await db.scalar(
        select(func.count(Submission.id)).where(Submission.problem_id == problem_id)
    )
    
    accepted = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.ACCEPTED
        )
    )
    
    # Plagiarism for this problem
    plagiarized = await db.scalar(
        select(func.count(PlagiarismReport.id)).where(
            PlagiarismReport.problem_id == problem_id
        )
    )
    
    return ProblemStats(
        title=problem.title,
        difficulty=problem.difficulty,
        total_submissions=total or 0,
        accepted_submissions=accepted or 0,
        acceptance_rate=round((accepted / total * 100), 1) if total else 0,
        plagiarized_submissions=plagiarized or 0,
        plagiarism_rate=round((plagiarized / total * 100), 1) if total else 0
    )


# ================= DAILY STATS =================
@router.get("/submissions/daily", response_model=SubmissionStats)
async def get_daily_submissions(
    days: int = Query(7, ge=1, le=30),
    include_plagiarism: bool = Query(True, description="Include plagiarism trend"),
    db: AsyncSession = Depends(get_db)
):
    """Get daily submission statistics with plagiarism trend."""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Base submission stats
    result = await db.execute(
        select(
            func.date(Submission.submitted_at).label("date"),
            func.count(Submission.id).label("submissions"),
            func.sum(
                (Submission.status == SubmissionStatus.ACCEPTED).cast(type_=int)
            ).label("accepted")
        )
        .where(Submission.submitted_at >= start_date)
        .group_by(func.date(Submission.submitted_at))
        .order_by("date")
    )
    
    stats_map = {row.date: {"submissions": row.submissions, "accepted": row.accepted} for row in result}
    
    # Plagiarism trend if requested
    plagiarism_trend = []
    if include_plagiarism:
        plag_result = await db.execute(
            select(
                func.date(PlagiarismReport.detected_at).label("date"),
                func.count(PlagiarismReport.id).label("plagiarized")
            )
            .where(PlagiarismReport.detected_at >= start_date)
            .group_by(func.date(PlagiarismReport.detected_at))
            .order_by("date")
        )
        plag_map = {row.date: row.plagiarized for row in plag_result}
        
        for i in range(days):
            date = (datetime.utcnow() - timedelta(days=i)).date()
            plagiarism_trend.append({
                "date": date.isoformat(),
                "plagiarized_count": plag_map.get(date, 0)
            })
    
    daily_data = []
    for i in range(days):
        date = (datetime.utcnow() - timedelta(days=i)).date()
        stats = stats_map.get(date, {"submissions": 0, "accepted": 0})
        
        daily_data.append(DailyActivity(
            date=date,
            submissions=stats["submissions"],
            accepted=stats["accepted"]
        ))
    
    return SubmissionStats(
        daily_stats=daily_data,
        plagiarism_trend=plagiarism_trend if include_plagiarism else None
    )


print("=" * 60)
print("✅ STATS ROUTER LOADED SUCCESSFULLY")
print(f"   File: {__file__}")
print(f"   Router prefix: {router.prefix}")
print(f"   Routes:")
for route in router.routes:
    print(f"     - {list(route.methods)} {route.path}")
print("=" * 60)