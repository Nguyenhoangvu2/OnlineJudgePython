# backend/app/workers/judge_worker.py

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta

from celery import Task
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.core.websocket_manager import ws_manager
from app.models.submission import Submission, SubmissionStatus
from app.models.problem import Problem
from app.models.testcase import TestCase
from app.services.judge_service import JudgeService
from app.core.redis_client import redis_client

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# Initialize judge service
judge_service = JudgeService()


class JudgeTask(Task):
    """Custom task class with database session handling."""
    
    _db = None
    _auto_retry_for = (Exception,)
    max_retries = 3
    default_retry_delay = 60
    
    async def get_db(self) -> AsyncSession:
        if self._db is None:
            self._db = AsyncSessionLocal()
        return self._db
    
    async def close_db(self):
        if self._db:
            await self._db.close()
            self._db = None
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        submission_id = args[0] if args else None
        logger.error(f"❌ Judge task {task_id} failed for submission {submission_id}: {exc}")
        if submission_id:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_mark_submission_as_failed(submission_id, str(exc)))
            finally:
                loop.close()
    
    def on_success(self, retval, task_id, args, kwargs):
        submission_id = args[0] if args else None
        logger.info(f"✅ Judge task {task_id} succeeded for submission {submission_id}")


async def _mark_submission_as_failed(submission_id: int, error_message: str):
    """Mark submission as failed in database."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Submission).where(Submission.id == submission_id))
        submission = result.scalar_one_or_none()
        if submission:
            submission.status = SubmissionStatus.INTERNAL_ERROR
            submission.error_message = f"Judge worker error: {error_message[:500]}"
            await db.commit()
            logger.info(f"Submission {submission_id} marked as failed")


async def _update_submission_status_async(submission_id: int, status: SubmissionStatus, error_message: str = None):
    """Update submission status asynchronously."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Submission).where(Submission.id == submission_id))
        submission = result.scalar_one_or_none()
        if submission:
            submission.status = status
            if error_message:
                submission.error_message = error_message[:500]
            await db.commit()


@celery_app.task(
    bind=True,
    base=JudgeTask,
    name="judge_submission",
    queue="judge",
    max_retries=3,
    default_retry_delay=60,
    time_limit=120,
    soft_time_limit=110,
    acks_late=True
)
def judge_submission(self, submission_id: int) -> Dict[str, Any]:
    """Judge a single submission."""
    logger.info(f"📝 Starting judge task for submission {submission_id}")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(_judge_submission_async(submission_id))
        return result
    except Exception as e:
        logger.error(f"Judge task failed for submission {submission_id}: {e}")
        raise self.retry(exc=e, countdown=60)
    finally:
        loop.close()


async def _judge_submission_async(submission_id: int) -> Dict[str, Any]:
    """Async implementation of submission judging."""
    async with AsyncSessionLocal() as db:
        # Get submission with lock
        result = await db.execute(
            select(Submission).where(Submission.id == submission_id).with_for_update()
        )
        submission = result.scalar_one_or_none()
        
        if not submission:
            return {"error": "Submission not found", "submission_id": submission_id}
        
        if submission.status != SubmissionStatus.PENDING:
            return {
                "submission_id": submission_id,
                "status": submission.status.value if submission.status else "unknown",
                "message": "Already judged"
            }
        
        # Mark as judging
        submission.status = SubmissionStatus.JUDGING
        await db.commit()
        
        logger.info(f"🔍 Judging submission {submission_id} for problem {submission.problem_id}")
        
        # Get problem details
        problem_result = await db.execute(
            select(Problem).where(Problem.id == submission.problem_id)
        )
        problem = problem_result.scalar_one_or_none()
        
        if not problem:
            submission.status = SubmissionStatus.INTERNAL_ERROR
            submission.error_message = "Problem not found"
            await db.commit()
            return {"error": "Problem not found", "submission_id": submission_id}
        
        # Get test cases
        testcase_result = await db.execute(
            select(TestCase)
            .where(TestCase.problem_id == submission.problem_id)
            .order_by(TestCase.sort_order)
        )
        testcases = testcase_result.scalars().all()
        
        if not testcases:
            submission.status = SubmissionStatus.INTERNAL_ERROR
            submission.error_message = "No test cases found"
            await db.commit()
            return {"error": "No test cases", "submission_id": submission_id}
        
        # Prepare test cases for judge
        testcase_list = [
            {
                "input": tc.input_data,
                "expected_output": tc.expected_output,
                "weight": tc.weight,
                "is_sample": tc.is_sample
            }
            for tc in testcases
        ]
        
        # Run judge
        try:
            judge_result = await judge_service.judge_submission(
                code=submission.code,
                testcases=testcase_list,
                time_limit=problem.time_limit,
                memory_limit=problem.memory_limit,
                submission_id=submission_id,
                problem_id=problem.id
            )
        except Exception as e:
            logger.error(f"Judge service error for submission {submission_id}: {e}")
            judge_result = {
                "status": "internal_error",
                "score": 0,
                "passed_testcases": 0,
                "total_testcases": len(testcases),
                "execution_time": 0,
                "memory_used": 0,
                "error_message": str(e)
            }
        
        # Update submission with results
        status_value = judge_result.get("status", "internal_error")
        if isinstance(status_value, str):
            status_map = {
                "accepted": SubmissionStatus.ACCEPTED,
                "wrong_answer": SubmissionStatus.WRONG_ANSWER,
                "time_limit_exceeded": SubmissionStatus.TIME_LIMIT_EXCEEDED,
                "memory_limit_exceeded": SubmissionStatus.MEMORY_LIMIT_EXCEEDED,
                "runtime_error": SubmissionStatus.RUNTIME_ERROR,
                "compilation_error": SubmissionStatus.COMPILATION_ERROR,
                "internal_error": SubmissionStatus.INTERNAL_ERROR,
                "pending": SubmissionStatus.PENDING,
                "judging": SubmissionStatus.JUDGING,
            }
            submission.status = status_map.get(status_value, SubmissionStatus.INTERNAL_ERROR)
        else:
            submission.status = status_value
        
        submission.score = judge_result.get("score", 0)
        submission.execution_time = judge_result.get("execution_time")
        submission.memory_used = judge_result.get("memory_used")
        submission.passed_testcases = judge_result.get("passed_testcases", 0)
        submission.total_testcases = judge_result.get("total_testcases", len(testcases))
        submission.judged_at = _utc_now()
        
        if judge_result.get("error_message"):
            submission.error_message = judge_result["error_message"][:500]
        
        await db.commit()
        
        # Cache result in Redis
        await redis_client.set(
            f"submission:{submission_id}:result",
            {
                "status": submission.status.value if submission.status else "unknown",
                "score": submission.score,
                "execution_time": submission.execution_time,
                "memory_used": submission.memory_used,
                "passed_testcases": submission.passed_testcases,
                "total_testcases": submission.total_testcases
            },
            expire=3600
        )
        
        logger.info(f"✅ Submission {submission_id} judged: {submission.status.value if submission.status else 'unknown'} (Score: {submission.score})")
        
        # ✅ Trigger plagiarism scan for accepted submissions
        if submission.status == SubmissionStatus.ACCEPTED:
            logger.info(f"🔍 Triggering plagiarism scan for submission {submission_id}")
            try:
                from app.workers.plagiarism_worker import scan_plagiarism
                scan_plagiarism.delay(problem_id=submission.problem_id, submission_ids=[submission_id])
            except ImportError as e:
                logger.warning(f"Plagiarism worker not available: {e}")
        
        return {
            "submission_id": submission_id,
            "status": submission.status.value if submission.status else "unknown",
            "score": submission.score,
            "passed_testcases": submission.passed_testcases,
            "total_testcases": submission.total_testcases,
            "execution_time": submission.execution_time,
            "memory_used": submission.memory_used
        }


@celery_app.task(
    bind=True,
    name="rejudge_submission",
    queue="judge",
    max_retries=2,
    default_retry_delay=30
)
def rejudge_submission(self, submission_id: int) -> Dict[str, Any]:
    """Re-judge a submission (force rejudge)."""
    logger.info(f"🔄 Rejudging submission {submission_id}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _reset_submission():
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Submission).where(Submission.id == submission_id)
            )
            submission = result.scalar_one_or_none()
            if submission:
                submission.status = SubmissionStatus.PENDING
                submission.judged_at = None
                submission.score = 0
                submission.passed_testcases = 0
                submission.error_message = None
                await db.commit()
                return True
            return False
    
    try:
        reset_success = loop.run_until_complete(_reset_submission())
        loop.close()
        
        if not reset_success:
            return {"error": "Submission not found", "submission_id": submission_id}
        
        # Queue the judging task
        task = judge_submission.delay(submission_id)
        return {
            "submission_id": submission_id,
            "task_id": task.id,
            "status": "queued"
        }
    except Exception as e:
        logger.error(f"Failed to rejudge submission {submission_id}: {e}")
        return {"error": str(e), "submission_id": submission_id}
    finally:
        if not loop.is_closed():
            loop.close()


@celery_app.task(
    name="batch_judge",
    queue="judge",
    time_limit=600,
    soft_time_limit=540
)
def batch_judge(submission_ids: List[int]) -> Dict[str, Any]:
    """Judge multiple submissions in batch."""
    logger.info(f"📦 Batch judging {len(submission_ids)} submissions")
    results = []
    for submission_id in submission_ids:
        try:
            task = judge_submission.delay(submission_id)
            results.append({
                "submission_id": submission_id,
                "task_id": task.id,
                "status": "queued"
            })
        except Exception as e:
            results.append({
                "submission_id": submission_id,
                "error": str(e),
                "status": "failed"
            })
    
    return {
        "total": len(submission_ids),
        "queued": len([r for r in results if r["status"] == "queued"]),
        "failed": len([r for r in results if r["status"] == "failed"]),
        "tasks": results
    }


# ================= CLEANUP TASKS =================

@celery_app.task(
    name="cleanup_pending_submissions",
    queue="cleanup",
    time_limit=300,
    soft_time_limit=270
)
def cleanup_pending_submissions() -> Dict[str, Any]:
    """
    Clean up submissions that have been pending for too long.
    This task is called by Celery Beat periodically.
    """
    logger.info("🧹 Running cleanup for pending submissions")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            timeout_time = _utc_now() - timedelta(minutes=30)
            
            result = await db.execute(
                select(Submission).where(
                    and_(
                        Submission.status == SubmissionStatus.PENDING,
                        Submission.submitted_at < timeout_time
                    )
                )
            )
            stuck_submissions = result.scalars().all()
            
            cleaned_count = 0
            for submission in stuck_submissions:
                submission.status = SubmissionStatus.INTERNAL_ERROR
                submission.error_message = "Judging timeout - submission stuck in pending for too long"
                cleaned_count += 1
                logger.warning(f"Marked submission {submission.id} as failed due to timeout")
            
            await db.commit()
            return cleaned_count
    
    try:
        cleaned_count = loop.run_until_complete(_cleanup())
        loop.close()
        logger.info(f"✅ Cleaned up {cleaned_count} stuck submissions")
        return {"cleaned": cleaned_count, "status": "success"}
    except Exception as e:
        logger.error(f"Error in cleanup task: {e}")
        return {"error": str(e), "status": "failed"}
    finally:
        if not loop.is_closed():
            loop.close()


@celery_app.task(
    name="force_cleanup_submission",
    queue="cleanup"
)
def force_cleanup_submission(submission_id: int) -> Dict[str, Any]:
    """Forcefully clean up a specific submission."""
    logger.info(f"🔧 Force cleaning submission {submission_id}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _force_cleanup():
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Submission).where(
                    and_(
                        Submission.id == submission_id,
                        Submission.status.in_([SubmissionStatus.PENDING, SubmissionStatus.JUDGING])
                    )
                )
            )
            submission = result.scalar_one_or_none()
            
            if submission:
                submission.status = SubmissionStatus.INTERNAL_ERROR
                submission.error_message = "Force cleaned by admin"
                await db.commit()
                return True
            return False
    
    try:
        cleaned = loop.run_until_complete(_force_cleanup())
        loop.close()
        
        if cleaned:
            logger.info(f"Submission {submission_id} force cleaned")
            return {"submission_id": submission_id, "cleaned": True, "status": "success"}
        else:
            return {
                "submission_id": submission_id,
                "cleaned": False,
                "message": "Submission not in pending/judging state or not found",
                "status": "success"
            }
    except Exception as e:
        logger.error(f"Error force cleaning submission {submission_id}: {e}")
        return {"error": str(e), "status": "failed"}
    finally:
        if not loop.is_closed():
            loop.close()


print("=" * 60)
print("✅ JUDGE WORKER LOADED SUCCESSFULLY")
print("   Available tasks:")
print("     - judge_submission")
print("     - rejudge_submission")
print("     - batch_judge")
print("     - cleanup_pending_submissions")
print("     - force_cleanup_submission")
print("=" * 60)