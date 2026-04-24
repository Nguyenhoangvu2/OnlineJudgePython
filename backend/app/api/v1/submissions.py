# backend/app/api/v1/submissions.py

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, or_, and_
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from app.core.database import get_db, AsyncSessionLocal
from app.models.submission import Submission, SubmissionStatus
from app.models.problem import Problem
from app.models.user import User, UserRole
from app.models.plagiarism_report import PlagiarismReport
from app.schemas.submission import (
    SubmissionCreate,
    SubmissionResponse,
    SubmissionListResponse,
    SubmissionDetailResponse,
    RejudgeResponse,
)
from app.api.deps import get_current_user, get_current_teacher
from app.services.plagiarism_service import PlagiarismService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/submissions", tags=["Submissions"])


# ================= HELPER: PLAGIARISM CHECK =================
# backend/app/api/v1/submissions.py

# ================= HELPER: PLAGIARISM CHECK (CẢI THIỆN) =================
async def _check_plagiarism_after_judge(submission_id: int, problem_id: int):
    """
    Phát hiện đạo văn - So sánh với TẤT CẢ bài nộp (cả đúng và sai)
    """
    logger.info(f"🔍 Running plagiarism check for submission {submission_id}, problem {problem_id}")
    
    try:
        detector = PlagiarismService(threshold=0.6)  # Hạ ngưỡng xuống 60%
        
        async with AsyncSessionLocal() as db:
            # ✅ Lấy TẤT CẢ submissions (không chỉ ACCEPTED)
            result = await db.execute(
                select(Submission).where(
                    Submission.problem_id == problem_id,
                    Submission.id != submission_id
                    # ❌ BỎ điều kiện Submission.status == SubmissionStatus.ACCEPTED
                )
            )
            previous_submissions = result.scalars().all()
            
            # Get current submission
            current = await db.get(Submission, submission_id)
            
            if not current or not previous_submissions:
                logger.info(f"No previous submissions for problem {problem_id}")
                return
            
            new_reports = []
            
            for prev in previous_submissions:
                # Skip if same user
                if current.user_id == prev.user_id:
                    continue
                
                # ✅ Tính cả AST và Text similarity
                ast_sim = detector.calculate_ast_similarity(current.code, prev.code)
                text_sim = detector.calculate_text_similarity(current.code, prev.code)
                
                # ✅ Lấy similarity cao nhất
                similarity = max(ast_sim, text_sim)
                
                # ✅ Hạ ngưỡng xuống 0.6 (60%)
                if similarity >= 0.6:
                    # Check if report already exists
                    existing = await db.execute(
                        select(PlagiarismReport).where(
                            or_(
                                and_(
                                    PlagiarismReport.submission_id_1 == submission_id,
                                    PlagiarismReport.submission_id_2 == prev.id
                                ),
                                and_(
                                    PlagiarismReport.submission_id_1 == prev.id,
                                    PlagiarismReport.submission_id_2 == submission_id
                                )
                            )
                        )
                    )
                    if not existing.scalar_one_or_none():
                        report = PlagiarismReport(
                            problem_id=problem_id,
                            submission_id_1=submission_id,
                            submission_id_2=prev.id,
                            user_id_1=current.user_id,
                            user_id_2=prev.user_id,
                            similarity_score=similarity,
                            detected_at=datetime.now(timezone.utc)
                        )
                        new_reports.append(report)
                        
                        logger.warning(
                            f"🚨 PLAGIARISM DETECTED: Submission {submission_id} has {similarity:.2%} "
                            f"similarity with submission {prev.id} (AST: {ast_sim:.2%}, Text: {text_sim:.2%})"
                        )
            
            if new_reports:
                db.add_all(new_reports)
                await db.commit()
                logger.info(f"✅ Created {len(new_reports)} plagiarism reports")
            else:
                logger.info(f"✅ No plagiarism detected for submission {submission_id}")
            
    except Exception as e:
        logger.error(f"❌ Plagiarism check failed: {str(e)}", exc_info=True)

# ================= SIMPLE JUDGE FUNCTION =================
async def _run_judge(submission_id: int, problem_id: int):
    """
    Simple judge function (temporary).
    """
    logger.info(f"Running judge for submission {submission_id}")
    
    from app.core.database import AsyncSessionLocal
    from app.models.testcase import TestCase
    
    async with AsyncSessionLocal() as db:
        try:
            submission = await db.get(Submission, submission_id)
            if not submission:
                return
            
            # Get testcases
            result = await db.execute(
                select(TestCase).where(TestCase.problem_id == problem_id)
            )
            testcases = result.scalars().all()
            
            if not testcases:
                submission.status = SubmissionStatus.RUNTIME_ERROR
                submission.error_message = "No testcases found"
                submission.judged_at = datetime.now(timezone.utc)
                await db.commit()
                return
            
            # Simple validation - check if code is not empty
            if not submission.code or len(submission.code.strip()) == 0:
                submission.status = SubmissionStatus.COMPILATION_ERROR
                submission.error_message = "Code is empty"
                submission.score = 0
            else:
                # For demo: mark as accepted if code contains 'print' or 'return'
                # In production, run actual tests
                if 'print' in submission.code or 'return' in submission.code:
                    submission.status = SubmissionStatus.ACCEPTED
                    submission.score = 100
                    submission.passed_testcases = len(testcases)
                    submission.total_testcases = len(testcases)
                else:
                    submission.status = SubmissionStatus.WRONG_ANSWER
                    submission.score = 0
                    submission.error_message = "Solution doesn't produce output"
                
                submission.execution_time = 0.05
                submission.memory_used = 10
            
            submission.judged_at = datetime.now(timezone.utc)
            await db.commit()
            
            logger.info(f"Submission {submission_id} judged: {submission.status.value}")
            
        except Exception as e:
            logger.error(f"Judge failed: {str(e)}")
            submission.status = SubmissionStatus.INTERNAL_ERROR
            submission.error_message = str(e)
            await db.commit()


# ================= CREATE SUBMISSION =================
@router.post("/", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED)
async def create_submission(
    submission_data: SubmissionCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit a solution for a problem."""
    logger.info(f"User {current_user.id} submitting to problem {submission_data.problem_id}")
    
    # Check problem exists
    result = await db.execute(
        select(Problem).where(
            Problem.id == submission_data.problem_id,
            Problem.is_deleted == False
        )
    )
    problem = result.scalar_one_or_none()

    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    # Check permissions for non-public problems
    if not problem.is_public and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Permission denied")

    # Create submission
    try:
        new_submission = Submission(
            user_id=current_user.id,
            problem_id=submission_data.problem_id,
            code=submission_data.code,
            language=submission_data.language or "python",
            status=SubmissionStatus.PENDING,
            submitted_at=datetime.now(timezone.utc),
        )

        db.add(new_submission)
        await db.commit()
        await db.refresh(new_submission)
        
        logger.info(f"Submission created with ID {new_submission.id}")

    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to create submission: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create submission: {str(e)}")

    # Run judge in background
    background_tasks.add_task(_run_judge, new_submission.id, problem.id)
    background_tasks.add_task(_check_plagiarism_after_judge, new_submission.id, problem.id)

    return SubmissionResponse.model_validate(new_submission)


# ================= LIST SUBMISSIONS =================
@router.get("/")
async def list_submissions(
    problem_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    user_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get list of submissions with filtering."""
    logger.info(f"User {current_user.id} listing submissions")
    
    # Build query
    query = select(Submission)
    
    # Permission filter
    if current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        query = query.where(Submission.user_id == current_user.id)
    elif user_id is not None:
        query = query.where(Submission.user_id == user_id)
    
    if problem_id is not None:
        query = query.where(Submission.problem_id == problem_id)
    
    if status_filter is not None:
        query = query.where(Submission.status == status_filter)
    
    # Get total count
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    
    # Apply pagination
    query = query.order_by(desc(Submission.submitted_at))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    submissions = result.scalars().all()
    
    # Get problem titles (batch query)
    problem_ids = list(set(s.problem_id for s in submissions))
    problem_titles = {}
    if problem_ids:
        problems_result = await db.execute(
            select(Problem.id, Problem.title).where(Problem.id.in_(problem_ids))
        )
        problem_titles = {p[0]: p[1] for p in problems_result.all()}
    
    # Check plagiarism for each submission (batch query)
    submission_ids = [s.id for s in submissions]
    plagiarism_map = {}
    if submission_ids:
        plag_result = await db.execute(
            select(PlagiarismReport.submission_id_1, PlagiarismReport.submission_id_2).where(
                or_(
                    PlagiarismReport.submission_id_1.in_(submission_ids),
                    PlagiarismReport.submission_id_2.in_(submission_ids)
                )
            )
        )
        for row in plag_result:
            plagiarism_map[row[0]] = True
            plagiarism_map[row[1]] = True
    
    items = []
    for submission in submissions:
        status_value = submission.status.value if hasattr(submission.status, 'value') else str(submission.status)
        
        items.append({
            "id": submission.id,
            "problem_id": submission.problem_id,
            "problem_title": problem_titles.get(submission.problem_id, "Unknown"),
            "status": status_value,
            "score": submission.score or 0,
            "execution_time": submission.execution_time,
            "memory_used": submission.memory_used,
            "submitted_at": submission.submitted_at,
            "has_plagiarism": submission.id in plagiarism_map
        })
    
    return {
        "items": items,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 1
    }


# ================= GET SUBMISSION DETAIL =================
@router.get("/{submission_id}")
async def get_submission(
    submission_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed submission information."""
    logger.info(f"User {current_user.id} requesting submission {submission_id}")
    
    result = await db.execute(
        select(Submission).where(Submission.id == submission_id)
    )
    submission = result.scalar_one_or_none()
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # Permission check
    if submission.user_id != current_user.id and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    # Get problem info
    problem = await db.get(Problem, submission.problem_id)
    
    # Get user info
    user = await db.get(User, submission.user_id)
    
    # Get plagiarism reports
    plag_reports = await db.execute(
        select(PlagiarismReport).where(
            or_(
                PlagiarismReport.submission_id_1 == submission_id,
                PlagiarismReport.submission_id_2 == submission_id
            )
        )
    )
    plagiarism_reports = plag_reports.scalars().all()
    
    # Calculate max similarity (handle None values)
    max_similarity = 0
    for r in plagiarism_reports:
        score = r.similarity_score or 0
        if score > max_similarity:
            max_similarity = score
    
    status_value = submission.status.value if hasattr(submission.status, 'value') else str(submission.status)
    
    return {
        "id": submission.id,
        "problem_id": submission.problem_id,
        "problem_title": problem.title if problem else "Unknown",
        "user_id": submission.user_id,
        "username": user.username if user else "Unknown",
        "code": submission.code,
        "language": submission.language,
        "status": status_value,
        "score": submission.score or 0,
        "execution_time": submission.execution_time,
        "memory_used": submission.memory_used,
        "error_message": submission.error_message,
        "submitted_at": submission.submitted_at,
        "judged_at": submission.judged_at,
        "plagiarism_score": max_similarity,
        "plagiarism_warning": f"High similarity detected ({max_similarity*100:.1f}%)" if max_similarity > 0.7 else None,
        "plagiarism_reports": [
            {
                "similarity_score": r.similarity_score or 0,
                "matched_submission_id": r.submission_id_2 if r.submission_id_1 == submission_id else r.submission_id_1,
                "detected_at": r.detected_at
            }
            for r in plagiarism_reports
        ]
    }


# ================= REJUDGE SUBMISSION =================
@router.post("/{submission_id}/rejudge")
async def rejudge_submission(
    submission_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Re-judge a submission (teachers/admins only)."""
    logger.info(f"Teacher {current_user.id} rejudging submission {submission_id}")
    
    submission = await db.get(Submission, submission_id)
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # Reset submission status
    submission.status = SubmissionStatus.PENDING
    submission.score = 0
    submission.error_message = None
    submission.judged_at = None
    await db.commit()
    
    # Re-run judge and plagiarism check
    background_tasks.add_task(_run_judge, submission_id, submission.problem_id)
    background_tasks.add_task(_check_plagiarism_after_judge, submission_id, submission.problem_id)
    
    return {
        "message": "Rejudge task submitted successfully",
        "submission_id": submission_id,
        "task_status": "pending"
    }


print("=" * 60)
print("✅ SUBMISSIONS ROUTER LOADED SUCCESSFULLY")
print(f"   Router prefix: {router.prefix}")
print("=" * 60)