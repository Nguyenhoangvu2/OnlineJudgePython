# backend/app/api/v1/problems.py

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_, or_, update
from sqlalchemy.orm import selectinload
from typing import Optional, List
import logging

from app.core.database import get_db
from app.models.problem import Problem
from app.models.testcase import TestCase
from app.models.submission import Submission, SubmissionStatus
from app.models.user import User, UserRole
from app.schemas.problem import (
    ProblemCreate, ProblemUpdate, ProblemResponse, 
    ProblemListResponse, SampleTestCaseResponse
)
from app.schemas.submission import SubmissionListResponse, SubmissionResponse
from app.api.deps import get_current_user, get_current_user_optional, get_current_teacher, get_current_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/problems", tags=["Problems"])


# ================= LIST PROBLEMS =================
@router.get("/")
async def list_problems(
    difficulty: Optional[str] = Query(None, description="easy, medium, hard"),
    search: Optional[str] = Query(None, description="Search by title"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of public problems.
    """
    logger.info(f"Listing problems - page: {page}, page_size: {page_size}")
    
    query = select(Problem).where(
        Problem.is_public == True,
        Problem.is_deleted == False
    )

    if difficulty:
        query = query.where(Problem.difficulty == difficulty)
    if search:
        query = query.where(Problem.title.ilike(f"%{search}%"))

    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    problems = result.scalars().all()

    return {
        "items": [ProblemListResponse.model_validate(p) for p in problems],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 0
    }


# ================= GET PROBLEM DETAIL =================
@router.get("/{problem_id}", response_model=ProblemResponse)
async def get_problem(
    problem_id: int,
    current_user = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """
    Get problem details by ID.
    """
    logger.info(f"Fetching problem {problem_id}")
    
    result = await db.execute(
        select(Problem).where(Problem.id == problem_id)
    )
    problem = result.scalar_one_or_none()

    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    # Check permission for private problems
    if not problem.is_public and (
        not current_user or current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]
    ):
        raise HTTPException(status_code=403, detail="Permission denied")

    # Get sample testcases
    testcase_result = await db.execute(
        select(TestCase).where(
            TestCase.problem_id == problem_id,
            TestCase.is_sample == True
        )
    )
    sample_testcases = testcase_result.scalars().all()

    # Build response
    response = ProblemResponse.model_validate(problem)
    response.sample_testcases = [
        SampleTestCaseResponse(
            input=tc.input_data,
            output=tc.expected_output,  
            description=tc.description
        )
        for tc in sample_testcases
    ]

    return response


# ================= CREATE PROBLEM =================
@router.post("/", response_model=ProblemResponse, status_code=status.HTTP_201_CREATED)
async def create_problem(
    problem_data: ProblemCreate,
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new problem (Teacher only).
    """
    logger.info(f"Teacher {current_user.id} creating problem: {problem_data.title}")
    
    try:
        new_problem = Problem(
            title=problem_data.title,
            description=problem_data.description,
            difficulty=problem_data.difficulty,
            time_limit=problem_data.time_limit,
            memory_limit=problem_data.memory_limit,
            is_public=problem_data.is_public,
            created_by=current_user.id
        )
        db.add(new_problem)
        await db.flush()

        # Add testcases
        for tc in problem_data.testcases:
            db.add(TestCase(
                problem_id=new_problem.id,
                input_data=tc.input_data,
                expected_output=tc.expected_output,
                is_sample=tc.is_sample,
                weight=tc.weight,
                description=getattr(tc, 'description', None)
            ))

        await db.commit()
        await db.refresh(new_problem)
        
        logger.info(f"Problem created successfully: {new_problem.id} - {new_problem.title}")
        return ProblemResponse.model_validate(new_problem)
        
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to create problem: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create problem: {str(e)}"
        )


# ================= UPDATE PROBLEM =================
@router.put("/{problem_id}", response_model=ProblemResponse)
async def update_problem(
    problem_id: int,
    problem_data: ProblemUpdate,
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing problem (Owner or Admin only).
    """
    logger.info(f"User {current_user.id} updating problem {problem_id}")
    
    result = await db.execute(select(Problem).where(Problem.id == problem_id))
    problem = result.scalar_one_or_none()

    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Permission denied")

    allowed_fields = ["title", "description", "difficulty", "time_limit", "memory_limit", "is_public"]

    for field, value in problem_data.model_dump(exclude_unset=True).items():
        if field in allowed_fields:
            setattr(problem, field, value)

    await db.commit()
    await db.refresh(problem)

    logger.info(f"Problem {problem_id} updated successfully")
    return ProblemResponse.model_validate(problem)


# ================= DELETE PROBLEM (SOFT DELETE) =================
@router.delete("/{problem_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_problem(
    problem_id: int,
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Soft delete a problem (Owner or Admin only).
    """
    logger.info(f"User {current_user.id} deleting problem {problem_id}")
    
    result = await db.execute(select(Problem).where(Problem.id == problem_id))
    problem = result.scalar_one_or_none()

    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Permission denied")

    problem.is_deleted = True
    await db.commit()
    
    logger.info(f"Problem {problem_id} soft deleted")


# ================= GET MY SUBMISSIONS (STUDENT) =================
@router.get("/{problem_id}/submissions")
async def get_my_submissions(
    problem_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get submissions for a specific problem (current user only).
    """
    logger.info(f"User {current_user.id} fetching submissions for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    query = select(Submission).where(
        Submission.problem_id == problem_id,
        Submission.user_id == current_user.id
    ).order_by(desc(Submission.submitted_at))
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    submissions = result.scalars().all()
    
    items = []
    for sub in submissions:
        plagiarism_score = getattr(sub, 'plagiarism_score', 0)
        if plagiarism_score is None:
            plagiarism_score = 0
        
        items.append({
            "id": sub.id,
            "problem_id": sub.problem_id,
            "problem_title": problem.title,
            "status": sub.status.value if hasattr(sub.status, 'value') else str(sub.status),
            "score": sub.score,
            "execution_time": sub.execution_time,
            "memory_used": sub.memory_used,
            "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
            "has_plagiarism": plagiarism_score > 0.7
        })
    
    return {
        "items": items,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total and total > 0 else 1
    }


# ================= GET ALL SUBMISSIONS (TEACHER) - THÊM MỚI =================
@router.get("/{problem_id}/submissions/all")
async def get_all_submissions(
    problem_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: Optional[int] = Query(None, description="Filter by user"),
    status: Optional[str] = Query(None, description="Filter by status"),
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all submissions for a problem (Teacher only).
    """
    logger.info(f"Teacher {current_user.id} fetching all submissions for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not your problem")
    
    query = select(Submission).where(Submission.problem_id == problem_id)
    
    if user_id:
        query = query.where(Submission.user_id == user_id)
    if status:
        query = query.where(Submission.status == status)
    
    query = query.order_by(desc(Submission.submitted_at))
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    submissions = result.scalars().all()
    
    user_ids = list(set(s.user_id for s in submissions))
    users_result = await db.execute(
        select(User.id, User.username, User.full_name).where(User.id.in_(user_ids))
    )
    user_map = {u[0]: {"username": u[1], "full_name": u[2]} for u in users_result}
    
    items = []
    for sub in submissions:
        user_info = user_map.get(sub.user_id, {"username": "Unknown", "full_name": None})
        plagiarism_score = getattr(sub, 'plagiarism_score', 0)
        
        items.append({
            "id": sub.id,
            "user_id": sub.user_id,
            "username": user_info["username"],
            "full_name": user_info["full_name"],
            "status": sub.status.value if hasattr(sub.status, 'value') else str(sub.status),
            "score": sub.score,
            "execution_time": sub.execution_time,
            "memory_used": sub.memory_used,
            "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
            "has_plagiarism": (plagiarism_score or 0) > 0.7
        })
    
    return {
        "items": items,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 1
    }


# ================= REJUDGE PROBLEM (TEACHER) - THÊM MỚI =================
@router.post("/{problem_id}/rejudge")
async def rejudge_problem(
    problem_id: int,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Rejudge all submissions for a problem (Teacher only).
    """
    logger.info(f"Teacher {current_user.id} rejudging problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not your problem")
    
    # Reset all submissions to PENDING
    await db.execute(
        update(Submission)
        .where(Submission.problem_id == problem_id)
        .values(status=SubmissionStatus.PENDING, judged_at=None)
    )
    await db.commit()
    
    # Get all submission ids
    result = await db.execute(
        select(Submission.id).where(Submission.problem_id == problem_id)
    )
    submission_ids = [row[0] for row in result]
    
    if submission_ids:
        from app.workers.judge_worker import batch_judge
        batch_judge.delay(submission_ids)
        logger.info(f"Rejudge triggered for {len(submission_ids)} submissions")
    
    return {
        "message": f"Rejudge started for {len(submission_ids)} submissions",
        "problem_id": problem_id,
        "submission_count": len(submission_ids)
    }


# ================= GET PROBLEM STATS =================
@router.get("/{problem_id}/stats")
async def get_problem_stats(
    problem_id: int, 
    db: AsyncSession = Depends(get_db)
):
    """
    Get submission statistics for a problem.
    """
    logger.info(f"Fetching stats for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    total = await db.scalar(
        select(func.count(Submission.id)).where(Submission.problem_id == problem_id)
    ) or 0

    accepted = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.ACCEPTED
        )
    ) or 0
    
    wrong_answer = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.WRONG_ANSWER
        )
    ) or 0
    
    time_limit_exceeded = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.TIME_LIMIT_EXCEEDED
        )
    ) or 0
    
    runtime_error = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.RUNTIME_ERROR
        )
    ) or 0

    plagiarism_count = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.problem_id == problem_id,
            Submission.plagiarism_score > 0.7
        )
    ) or 0

    return {
        "problem_id": problem_id,
        "problem_title": problem.title,
        "total_submissions": total,
        "accepted_submissions": accepted,
        "acceptance_rate": round((accepted / total * 100), 1) if total > 0 else 0,
        "status_breakdown": {
            "accepted": accepted,
            "wrong_answer": wrong_answer,
            "time_limit_exceeded": time_limit_exceeded,
            "runtime_error": runtime_error
        },
        "plagiarism_count": plagiarism_count,
        "plagiarism_rate": round((plagiarism_count / total * 100), 1) if total > 0 else 0
    }


# ================= GET MY PROBLEMS (TEACHER) =================
@router.get("/my/problems")
async def get_my_problems(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get problems created by current teacher.
    """
    logger.info(f"Teacher {current_user.id} fetching their problems")
    
    query = select(Problem).where(
        Problem.created_by == current_user.id,
        Problem.is_deleted == False
    ).order_by(desc(Problem.created_at))
    
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    problems = result.scalars().all()
    
    return {
        "items": [ProblemListResponse.model_validate(p) for p in problems],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total and total > 0 else 1
    }


# ================= GET PROBLEM PLAGIARISM REPORTS (TEACHER) - THÊM MỚI =================
@router.get("/{problem_id}/plagiarism")
async def get_problem_plagiarism(
    problem_id: int,
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get plagiarism reports for a problem (Teacher only).
    """
    logger.info(f"Teacher {current_user.id} fetching plagiarism for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not your problem")
    
    from app.models.plagiarism_report import PlagiarismReport
    
    result = await db.execute(
        select(PlagiarismReport).where(PlagiarismReport.problem_id == problem_id)
        .order_by(desc(PlagiarismReport.similarity_score))
    )
    reports = result.scalars().all()
    
    # Get user info
    user_ids = set()
    for r in reports:
        user_ids.add(r.user_id_1)
        user_ids.add(r.user_id_2)
    
    users_result = await db.execute(
        select(User.id, User.username, User.full_name).where(User.id.in_(user_ids))
    )
    user_map = {u[0]: {"username": u[1], "full_name": u[2]} for u in users_result}
    
    reports_data = []
    for r in reports:
        reports_data.append({
            "id": r.id,
            "submission_id_1": r.submission_id_1,
            "submission_id_2": r.submission_id_2,
            "username_1": user_map.get(r.user_id_1, {}).get("username", "Unknown"),
            "username_2": user_map.get(r.user_id_2, {}).get("username", "Unknown"),
            "similarity_score": r.similarity_score,
            "similarity_percentage": round(r.similarity_score * 100, 2),
            "level": r.level.value if hasattr(r.level, 'value') else str(r.level),
            "detected_at": r.detected_at.isoformat() if r.detected_at else None,
            "is_reviewed": r.is_reviewed
        })
    
    return {
        "problem_id": problem_id,
        "problem_title": problem.title,
        "total_reports": len(reports_data),
        "high_risk": len([r for r in reports_data if r["similarity_score"] >= 0.7]),
        "medium_risk": len([r for r in reports_data if 0.5 <= r["similarity_score"] < 0.7]),
        "low_risk": len([r for r in reports_data if 0.3 <= r["similarity_score"] < 0.5]),
        "reports": reports_data
    }


# ================= TRIGGER PLAGIARISM SCAN (TEACHER) - THÊM MỚI =================
@router.post("/{problem_id}/plagiarism/scan")
async def trigger_plagiarism_scan(
    problem_id: int,
    threshold: float = Query(0.7, ge=0.3, le=0.9),
    current_user = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger plagiarism scan for a problem (Teacher only).
    """
    logger.info(f"Teacher {current_user.id} triggering plagiarism scan for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem.created_by != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not your problem")
    
    from app.workers.plagiarism_worker import scan_plagiarism
    task = scan_plagiarism.delay(problem_id=problem_id, threshold=threshold)
    
    return {
        "message": f"Plagiarism scan started for problem {problem_id}",
        "problem_id": problem_id,
        "threshold": threshold,
        "task_id": task.id,
        "status": "processing"
    }


# ================= GET TEST CASES (TEACHER) - THÊM MỚI =================
@router.get("/{problem_id}/testcases")
async def get_problem_testcases(
    problem_id: int,
    include_hidden: bool = False,
    current_user = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """
    Get test cases for a problem.
    - Students: only sample test cases
    - Teachers: all test cases
    """
    logger.info(f"Fetching test cases for problem {problem_id}")
    
    problem = await db.get(Problem, problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    is_teacher = current_user and current_user.role in [UserRole.TEACHER, UserRole.ADMIN]
    is_owner = is_teacher and problem.created_by == current_user.id
    
    if include_hidden and not is_owner:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    query = select(TestCase).where(TestCase.problem_id == problem_id)
    
    if not is_teacher:
        query = query.where(TestCase.is_sample == True)
    
    query = query.order_by(TestCase.sort_order)
    result = await db.execute(query)
    testcases = result.scalars().all()
    
    return [
        {
            "id": tc.id,
            "input_data": tc.input_data,
            "expected_output": tc.expected_output,
            "is_sample": tc.is_sample,
            "is_hidden": getattr(tc, 'is_hidden', False),
            "weight": tc.weight,
            "description": tc.description,
            "sort_order": tc.sort_order
        }
        for tc in testcases
    ]


print("=" * 60)
print("✅ PROBLEMS ROUTER LOADED SUCCESSFULLY")
print(f"   Router prefix: {router.prefix}")
print("   Available endpoints:")
for route in router.routes:
    methods = list(route.methods) if route.methods else []
    if methods:
        print(f"     - {methods[0]:6} {route.path}")
print("=" * 60)