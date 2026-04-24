# backend/app/api/v1/users.py

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, case
from typing import Optional
import logging

from app.core.database import get_db
from app.models.user import User, UserRole
from app.models.submission import Submission, SubmissionStatus
from app.models.plagiarism_report import PlagiarismReport
from app.schemas.auth import UserResponse, MessageResponse, UserUpdate
from app.api.deps import get_current_user, get_current_admin, get_current_teacher

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


# ================= HELPER FUNCTION =================
def _get_plagiarism_risk_level(avg_score: float, flagged_count: int) -> str:
    """Determine plagiarism risk level based on statistics"""
    if avg_score > 0.7 or flagged_count > 3:
        return "HIGH"
    elif avg_score > 0.5 or flagged_count > 1:
        return "MEDIUM"
    elif flagged_count > 0:
        return "LOW"
    else:
        return "NONE"


# ================= LIST USERS (ADMIN ONLY) =================
@router.get("/")
async def list_users(
    role: Optional[str] = Query(None, description="Filter by role: student, teacher, admin"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    List all users with pagination. Only accessible by ADMIN.
    """
    logger.info(f"Admin {current_user.id} requested user list with role={role}")
    
    try:
        query = select(User)

        if role:
            try:
                role_enum = UserRole(role.lower())
                query = query.where(User.role == role_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, 
                    detail=f"Invalid role: {role}. Must be one of: student, teacher, admin"
                )

        total = await db.scalar(select(func.count()).select_from(query.subquery()))
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        users = result.scalars().all()

        return {
            "items": [UserResponse.model_validate(u) for u in users],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size if total else 0
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching users"
        )


# ================= GET USER BY ID =================
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user details by ID.
    - Users can view their own profile
    - Teachers and Admins can view any user
    """
    logger.info(f"User {current_user.id} requested info for user_id={user_id}")
    
    if current_user.id != user_id and current_user.role not in [UserRole.TEACHER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Permission denied. You can only view your own profile."
        )

    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")
    
    return UserResponse.model_validate(user)


# ================= UPDATE USER ROLE (ADMIN ONLY) =================
@router.put("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: int,
    role: str = Query(..., description="New role: student, teacher, admin"),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a user's role. Only accessible by ADMIN.
    Cannot modify another admin's role (security measure).
    """
    logger.info(f"Admin {current_user.id} changing role of user {user_id} to {role}")
    
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")

    # Protect admin accounts
    if user.role == UserRole.ADMIN and current_user.id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Cannot modify another admin's role"
        )

    try:
        new_role = UserRole(role.lower())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Invalid role: {role}. Must be one of: student, teacher, admin"
        )

    old_role = user.role
    user.role = new_role
    await db.commit()
    await db.refresh(user)

    logger.info(f"Changed user {user_id} role from {old_role} to {new_role}")
    return UserResponse.model_validate(user)


# ================= TOGGLE USER ACTIVE STATUS (ADMIN ONLY) =================
@router.post("/{user_id}/toggle-active", response_model=MessageResponse)
async def toggle_user_active(
    user_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Activate or deactivate a user account. Only accessible by ADMIN.
    Cannot deactivate your own account.
    """
    logger.info(f"Admin {current_user.id} toggling active status for user {user_id}")
    
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")

    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="You cannot change your own account status"
        )

    old_status = user.is_active
    user.is_active = not user.is_active
    await db.commit()

    status_text = "activated" if user.is_active else "deactivated"
    logger.info(f"User {user_id} {status_text}")
    
    return MessageResponse(
        message=f"User {status_text} successfully",
        details={
            "user_id": user_id,
            "username": user.username,
            "is_active": user.is_active
        }
    )


# ================= USER STATISTICS (WITH PLAGIARISM FROM PLAGIARISMREPORT) =================
@router.get("/{user_id}/stats")
async def get_user_stats(
    user_id: int,
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive statistics for a user including:
    - Total submissions
    - Accepted submissions
    - Solved problems
    - Acceptance rate
    - Plagiarism flags from PlagiarismReport table
    - Average plagiarism score
    """
    logger.info(f"Teacher {current_user.id} requested stats for user {user_id}")
    
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")

    # Basic submission stats
    total_submissions = await db.scalar(
        select(func.count(Submission.id)).where(Submission.user_id == user_id)
    )

    accepted_submissions = await db.scalar(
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

    # ========== PLAGIARISM STATS from PlagiarismReport ==========
    # Count plagiarism reports where user appears as user_id_1 or user_id_2
    plagiarism_flags = await db.scalar(
        select(func.count(PlagiarismReport.id)).where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            )
        )
    )

    # Average plagiarism score
    avg_plagiarism = await db.scalar(
        select(func.avg(PlagiarismReport.similarity_score)).where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            )
        )
    )

    # High-risk reports (>85% similarity)
    high_risk_count = await db.scalar(
        select(func.count(PlagiarismReport.id)).where(
            or_(
                PlagiarismReport.user_id_1 == user_id,
                PlagiarismReport.user_id_2 == user_id
            ),
            PlagiarismReport.similarity_score >= 0.85
        )
    )

    # Get most plagiarized submission
    most_plagiarized = await db.execute(
        select(
            PlagiarismReport.submission_id_1,
            PlagiarismReport.similarity_score,
            PlagiarismReport.problem_id
        )
        .where(PlagiarismReport.user_id_1 == user_id)
        .order_by(PlagiarismReport.similarity_score.desc())
        .limit(1)
    )
    most_plagiarized_result = most_plagiarized.first()

    logger.info(f"Stats for user {user_id}: total={total_submissions}, plagiarism_flags={plagiarism_flags}")

    return {
        "user_id": user_id,
        "username": user.username,
        "email": user.email,
        "role": user.role.value,
        
        # Submission stats
        "total_submissions": total_submissions or 0,
        "accepted_submissions": accepted_submissions or 0,
        "solved_problems": solved_problems or 0,
        "acceptance_rate": round((accepted_submissions / total_submissions * 100), 2)
        if total_submissions and total_submissions > 0 else 0,
        
        # Plagiarism stats
        "plagiarism": {
            "flagged_submissions": plagiarism_flags or 0,
            "high_risk_submissions": high_risk_count or 0,
            "average_similarity_score": round(avg_plagiarism or 0, 2),
            "most_plagiarized_submission": {
                "submission_id": most_plagiarized_result[0] if most_plagiarized_result else None,
                "similarity_score": round(most_plagiarized_result[1], 2) if most_plagiarized_result else 0,
                "problem_id": most_plagiarized_result[2] if most_plagiarized_result else None
            } if most_plagiarized_result else None,
            "risk_level": _get_plagiarism_risk_level(avg_plagiarism or 0, plagiarism_flags or 0)
        }
    }


# ================= CLASS LEADERBOARD (FOR TEACHERS) =================
@router.get("/leaderboard/plagiarism")
async def get_plagiarism_leaderboard(
    limit: int = Query(20, ge=1, le=100, description="Number of students to return"),
    current_user: User = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Get leaderboard of students with highest plagiarism scores.
    Uses PlagiarismReport table for accurate statistics.
    """
    logger.info(f"Teacher {current_user.id} requested plagiarism leaderboard")
    
    try:
        # Query students with their plagiarism statistics from PlagiarismReport
        query = (
            select(
                User.id,
                User.username,
                User.email,
                func.count(Submission.id).label("total_submissions"),
                func.count(PlagiarismReport.id).label("plagiarism_flags"),
                func.avg(PlagiarismReport.similarity_score).label("avg_plagiarism")
            )
            .outerjoin(Submission, User.id == Submission.user_id)
            .outerjoin(PlagiarismReport, 
                       or_(PlagiarismReport.user_id_1 == User.id, 
                           PlagiarismReport.user_id_2 == User.id))
            .where(User.role == UserRole.STUDENT)
            .group_by(User.id, User.username, User.email)
            .having(func.avg(PlagiarismReport.similarity_score) > 0.3)
            .order_by(func.avg(PlagiarismReport.similarity_score).desc())
            .limit(limit)
        )
        
        result = await db.execute(query)
        leaderboard = result.all()
        
        return {
            "items": [
                {
                    "user_id": row[0],
                    "username": row[1],
                    "email": row[2],
                    "total_submissions": row[3] or 0,
                    "plagiarism_flags": row[4] or 0,
                    "average_plagiarism_score": round(row[5] or 0, 2),
                    "risk_level": _get_plagiarism_risk_level(row[5] or 0, row[4] or 0)
                }
                for row in leaderboard
            ],
            "total": len(leaderboard),
            "limit": limit
        }
    
    except Exception as e:
        logger.error(f"Error fetching plagiarism leaderboard: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching leaderboard"
        )


# ================= GET MY PROFILE =================
@router.get("/me/profile", response_model=UserResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's profile.
    """
    logger.info(f"User {current_user.id} requested own profile")
    return UserResponse.model_validate(current_user)

# backend/app/api/v1/users.py

# ================= UPDATE MY PROFILE =================
@router.put("/me", response_model=UserResponse)
async def update_my_profile(
    profile_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user's profile.
    """
    logger.info(f"User {current_user.id} updating own profile")
    
    # Allowed fields to update
    allowed_fields = ["full_name", "phone", "student_id", "class_name", "avatar_url"]
    
    # Update only allowed fields
    for field, value in profile_data.model_dump(exclude_unset=True).items():
        if field in allowed_fields and hasattr(current_user, field):
            setattr(current_user, field, value)
    
    await db.commit()
    await db.refresh(current_user)
    
    return UserResponse.model_validate(current_user)

print("=" * 60)
print("✅ USERS ROUTER LOADED SUCCESSFULLY")
print(f"   File: {__file__}")
print(f"   Router prefix: {router.prefix}")
print(f"   Routes:")
for route in router.routes:
    print(f"     - {list(route.methods)} {route.path}")
print("=" * 60)
