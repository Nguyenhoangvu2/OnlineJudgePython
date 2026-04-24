# backend/app/services/submission_service.py

from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, update
from collections import defaultdict
import logging

from app.models.submission import Submission, SubmissionStatus
from app.models.problem import Problem
from app.models.plagiarism_report import PlagiarismReport
from app.schemas.submission import SubmissionCreate, SubmissionResponse, SubmissionFilter

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class SubmissionService:
    """Dịch vụ quản lý bài nộp."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ================= CREATE =================
    
    async def create_submission(
        self,
        user_id: int,
        problem_id: int,
        code: str,
        language: str = "python"
    ) -> Submission:
        """Tạo bài nộp mới."""
        logger.info(f"Creating submission: user={user_id}, problem={problem_id}")
        
        try:
            submission = Submission(
                user_id=user_id,
                problem_id=problem_id,
                code=code,
                language=language,
                status=SubmissionStatus.PENDING,
                code_length=len(code)
            )
            
            self.db.add(submission)
            await self.db.flush()
            
            # Update problem stats
            await self._increment_submission_count(problem_id)
            
            await self.db.commit()
            await self.db.refresh(submission)
            
            logger.info(f"Submission created: id={submission.id}")
            return submission
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create submission: {e}")
            raise
    
    # ================= UPDATE =================
    
    async def update_submission_result(
        self,
        submission_id: int,
        result: Dict[str, Any]
    ) -> Optional[Submission]:
        """Cập nhật kết quả chấm bài."""
        logger.info(f"Updating submission result: id={submission_id}")
        
        try:
            result_query = await self.db.execute(
                select(Submission).where(Submission.id == submission_id)
            )
            submission = result_query.scalar_one_or_none()
            
            if not submission:
                logger.warning(f"Submission {submission_id} not found")
                return None
            
            old_status = submission.status
            
            # Update fields
            submission.status = result.get('status', submission.status)
            submission.score = result.get('score', 0)
            submission.execution_time = result.get('execution_time')
            submission.memory_used = result.get('memory_used')
            submission.passed_testcases = result.get('passed_testcases', 0)
            submission.total_testcases = result.get('total_testcases', 0)
            submission.judged_at = _utc_now()
            
            if result.get('error_message'):
                submission.error_message = result['error_message']
            if result.get('stderr'):
                submission.stderr = result['stderr']
            
            await self.db.flush()
            
            # Update problem accepted count if newly accepted
            if submission.status == SubmissionStatus.ACCEPTED and old_status != SubmissionStatus.ACCEPTED:
                await self._increment_accepted_count(submission.problem_id)
            
            await self.db.commit()
            await self.db.refresh(submission)
            
            logger.info(f"Submission {submission_id} updated: status={submission.status.value}")
            return submission
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to update submission {submission_id}: {e}")
            raise
    
    # ================= GET =================
    
    async def get_submission(
        self,
        submission_id: int,
        user_id: Optional[int] = None
    ) -> Optional[Submission]:
        """Lấy bài nộp theo ID."""
        query = select(Submission).where(Submission.id == submission_id)
        
        if user_id:
            query = query.where(Submission.user_id == user_id)
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_submission_with_details(
        self,
        submission_id: int
    ) -> Optional[Dict[str, Any]]:
        """Lấy bài nộp kèm thông tin user và problem."""
        query = select(
            Submission,
            Problem.title.label("problem_title"),
            Problem.difficulty.label("problem_difficulty")
        ).join(Problem, Submission.problem_id == Problem.id).where(
            Submission.id == submission_id
        )
        
        result = await self.db.execute(query)
        row = result.first()
        
        if not row:
            return None
        
        submission = row[0]
        return {
            "submission": submission,
            "problem_title": row.problem_title,
            "problem_difficulty": row.problem_difficulty
        }
    
    async def get_user_submissions(
        self,
        user_id: int,
        filters: Optional[SubmissionFilter] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[List[Submission], int]:
        """Lấy danh sách bài nộp của user."""
        query = select(Submission).where(Submission.user_id == user_id)
        
        if filters:
            if filters.problem_id:
                query = query.where(Submission.problem_id == filters.problem_id)
            if filters.status:
                query = query.where(Submission.status == filters.status)
            if filters.min_score:
                query = query.where(Submission.score >= filters.min_score)
            if filters.max_score:
                query = query.where(Submission.score <= filters.max_score)
            if filters.from_date:
                query = query.where(Submission.submitted_at >= filters.from_date)
            if filters.to_date:
                query = query.where(Submission.submitted_at <= filters.to_date)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Get paginated results
        query = query.order_by(desc(Submission.submitted_at))
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        submissions = result.scalars().all()
        
        return submissions, total
    
    async def get_problem_submissions(
        self,
        problem_id: int,
        status: Optional[SubmissionStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[List[Submission], int]:
        """Lấy danh sách bài nộp của một bài tập."""
        query = select(Submission).where(Submission.problem_id == problem_id)
        
        if status:
            query = query.where(Submission.status == status)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Get paginated results
        query = query.order_by(desc(Submission.submitted_at))
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        submissions = result.scalars().all()
        
        return submissions, total
    
    async def get_pending_submissions(self, limit: int = 100) -> List[Submission]:
        """Lấy danh sách bài nộp đang chờ chấm."""
        query = select(Submission).where(
            Submission.status == SubmissionStatus.PENDING
        ).order_by(Submission.submitted_at).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    # ================= STATISTICS =================
    
    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Lấy thống kê bài nộp của user."""
        # Total submissions
        total_result = await self.db.execute(
            select(func.count()).where(Submission.user_id == user_id)
        )
        total = total_result.scalar() or 0
        
        # Accepted submissions
        accepted_result = await self.db.execute(
            select(func.count()).where(
                and_(
                    Submission.user_id == user_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
        )
        accepted = accepted_result.scalar() or 0
        
        # Solved problems (distinct)
        solved_result = await self.db.execute(
            select(func.count(Submission.problem_id.distinct())).where(
                and_(
                    Submission.user_id == user_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
        )
        solved = solved_result.scalar() or 0
        
        # Submissions by status
        status_stats = {}
        for status in SubmissionStatus:
            count_result = await self.db.execute(
                select(func.count()).where(
                    and_(
                        Submission.user_id == user_id,
                        Submission.status == status
                    )
                )
            )
            status_stats[status.value] = count_result.scalar() or 0
        
        # Submissions by day (last 7 days)
        seven_days_ago = _utc_now() - timedelta(days=7)
        daily_result = await self.db.execute(
            select(
                func.date(Submission.submitted_at).label('date'),
                func.count().label('count')
            )
            .where(
                and_(
                    Submission.user_id == user_id,
                    Submission.submitted_at >= seven_days_ago
                )
            )
            .group_by(func.date(Submission.submitted_at))
        )
        
        daily_stats = [{'date': str(row.date), 'count': row.count} for row in daily_result]
        
        # Plagiarism stats from PlagiarismReport table
        plagiarism_result = await self.db.execute(
            select(func.count(PlagiarismReport.id)).where(
                and_(
                    PlagiarismReport.user_id_1 == user_id,
                    PlagiarismReport.similarity_score > 0.7
                )
            )
        )
        plagiarism_flags = plagiarism_result.scalar() or 0
        
        # Also check as user_id_2
        plagiarism_result2 = await self.db.execute(
            select(func.count(PlagiarismReport.id)).where(
                and_(
                    PlagiarismReport.user_id_2 == user_id,
                    PlagiarismReport.similarity_score > 0.7
                )
            )
        )
        plagiarism_flags += plagiarism_result2.scalar() or 0
        
        return {
            'user_id': user_id,
            'total_submissions': total,
            'accepted_submissions': accepted,
            'solved_problems': solved,
            'acceptance_rate': round(accepted / total * 100, 2) if total > 0 else 0,
            'status_breakdown': status_stats,
            'daily_submissions': daily_stats,
            'plagiarism_flags': plagiarism_flags,
            'plagiarism_risk': 'high' if plagiarism_flags > 3 else 'medium' if plagiarism_flags > 0 else 'none'
        }
    
    async def get_problem_stats(self, problem_id: int) -> Dict[str, Any]:
        """Lấy thống kê bài nộp cho một problem."""
        # Total submissions
        total_result = await self.db.execute(
            select(func.count()).where(Submission.problem_id == problem_id)
        )
        total = total_result.scalar() or 0
        
        # Accepted submissions
        accepted_result = await self.db.execute(
            select(func.count()).where(
                and_(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
        )
        accepted = accepted_result.scalar() or 0
        
        # Submissions by status
        status_stats = {}
        for status in SubmissionStatus:
            count_result = await self.db.execute(
                select(func.count()).where(
                    and_(
                        Submission.problem_id == problem_id,
                        Submission.status == status
                    )
                )
            )
            status_stats[status.value] = count_result.scalar() or 0
        
        # Average execution time
        avg_time_result = await self.db.execute(
            select(func.avg(Submission.execution_time)).where(
                and_(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
        )
        avg_time = avg_time_result.scalar() or 0
        
        # Plagiarism stats
        plag_result = await self.db.execute(
            select(func.count(PlagiarismReport.id)).where(
                PlagiarismReport.problem_id == problem_id
            )
        )
        plagiarized_count = plag_result.scalar() or 0
        
        return {
            'problem_id': problem_id,
            'total_submissions': total,
            'accepted_submissions': accepted,
            'acceptance_rate': round(accepted / total * 100, 2) if total > 0 else 0,
            'status_breakdown': status_stats,
            'average_execution_time_ms': round(avg_time, 2) if avg_time else 0,
            'plagiarized_submissions': plagiarized_count,
            'plagiarism_rate': round(plagiarized_count / total * 100, 2) if total > 0 else 0
        }
    
    # ================= REJUDGE =================
    
    async def rejudge_submission(self, submission_id: int) -> Optional[Submission]:
        """Chấm lại bài nộp."""
        logger.info(f"Rejudging submission: id={submission_id}")
        
        submission = await self.get_submission(submission_id)
        
        if not submission:
            logger.warning(f"Submission {submission_id} not found for rejudge")
            return None
        
        # Reset submission
        submission.status = SubmissionStatus.PENDING
        submission.score = 0
        submission.judged_at = None
        submission.error_message = None
        submission.stderr = None
        submission.execution_time = None
        submission.memory_used = None
        submission.passed_testcases = 0
        
        await self.db.commit()
        await self.db.refresh(submission)
        
        logger.info(f"Submission {submission_id} reset for rejudge")
        return submission
    
    async def rejudge_problem_submissions(
        self,
        problem_id: int,
        status_filter: Optional[SubmissionStatus] = None
    ) -> int:
        """Chấm lại tất cả bài nộp của một problem."""
        logger.info(f"Rejudging all submissions for problem: {problem_id}")
        
        query = select(Submission).where(Submission.problem_id == problem_id)
        
        if status_filter:
            query = query.where(Submission.status == status_filter)
        
        result = await self.db.execute(query)
        submissions = result.scalars().all()
        
        count = 0
        for submission in submissions:
            submission.status = SubmissionStatus.PENDING
            submission.judged_at = None
            count += 1
        
        await self.db.commit()
        
        logger.info(f"Reset {count} submissions for problem {problem_id}")
        return count
    
    # ================= DELETE =================
    
    async def delete_submission(self, submission_id: int, user_id: Optional[int] = None) -> bool:
        """Xóa bài nộp."""
        query = select(Submission).where(Submission.id == submission_id)
        
        if user_id:
            query = query.where(Submission.user_id == user_id)
        
        result = await self.db.execute(query)
        submission = result.scalar_one_or_none()
        
        if not submission:
            return False
        
        await self.db.delete(submission)
        await self.db.commit()
        
        logger.info(f"Submission {submission_id} deleted")
        return True
    
    # ================= PRIVATE METHODS =================
    
    async def _increment_submission_count(self, problem_id: int):
        """Tăng số lượng bài nộp của problem."""
        try:
            # Get current problem first
            result = await self.db.execute(
                select(Problem).where(Problem.id == problem_id)
            )
            problem = result.scalar_one_or_none()
            if problem:
                problem.total_submissions = (problem.total_submissions or 0) + 1
                await self.db.flush()
        except Exception as e:
            logger.error(f"Failed to increment submission count for problem {problem_id}: {e}")
    
    async def _increment_accepted_count(self, problem_id: int):
        """Tăng số lượng bài accepted của problem."""
        try:
            # Get current problem first
            result = await self.db.execute(
                select(Problem).where(Problem.id == problem_id)
            )
            problem = result.scalar_one_or_none()
            if problem:
                problem.accepted_submissions = (problem.accepted_submissions or 0) + 1
                await self.db.flush()
        except Exception as e:
            logger.error(f"Failed to increment accepted count for problem {problem_id}: {e}")


print("=" * 60)
print("✅ SUBMISSION SERVICE LOADED SUCCESSFULLY")
print("=" * 60)