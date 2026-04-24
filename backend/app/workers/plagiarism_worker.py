# backend/app/workers/plagiarism_worker.py

import asyncio
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta, timezone
from collections import defaultdict

from celery import Task
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.core.websocket_manager import ws_manager
from app.models.submission import Submission, SubmissionStatus
from app.models.problem import Problem
from app.models.user import User, UserRole
from app.models.plagiarism_report import PlagiarismReport, PlagiarismLevel
from app.services.plagiarism_service import PlagiarismService, BatchPlagiarismScanner
from app.core.redis_client import redis_client

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# Initialize services
plagiarism_service = PlagiarismService()
batch_scanner = BatchPlagiarismScanner()


class PlagiarismTask(Task):
    """Custom task for plagiarism detection with database session."""
    
    _db = None
    _auto_retry_for = (Exception,)
    max_retries = 2
    default_retry_delay = 300  # 5 minutes
    
    async def get_db(self) -> AsyncSession:
        if self._db is None:
            self._db = AsyncSessionLocal()
        return self._db
    
    async def close_db(self):
        if self._db:
            await self._db.close()
            self._db = None
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        problem_id = args[0] if args else None
        logger.error(f"❌ Plagiarism task {task_id} failed for problem {problem_id}: {exc}")
    
    def on_success(self, retval, task_id, args, kwargs):
        problem_id = args[0] if args else None
        logger.info(f"✅ Plagiarism task {task_id} succeeded for problem {problem_id}")


@celery_app.task(
    bind=True,
    base=PlagiarismTask,
    name="scan_plagiarism",
    queue="plagiarism",
    max_retries=2,
    default_retry_delay=300,
    time_limit=1800,
    acks_late=True
)
def scan_plagiarism(
    self,
    problem_id: int,
    submission_ids: Optional[List[int]] = None,
    threshold: float = 0.5
) -> Dict[str, Any]:
    """Scan for plagiarism in a problem."""
    logger.info(f"🔍 Starting plagiarism scan for problem {problem_id}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(
            _scan_plagiarism_async(problem_id, submission_ids, threshold)
        )
        return result
    except Exception as e:
        logger.error(f"Plagiarism scan failed for problem {problem_id}: {e}")
        raise self.retry(exc=e, countdown=300)
    finally:
        loop.close()


async def _scan_plagiarism_async(
    problem_id: int,
    submission_ids: Optional[List[int]] = None,
    threshold: float = 0.5
) -> Dict[str, Any]:
    """Async implementation of plagiarism scan."""
    
    async with AsyncSessionLocal() as db:
        # Check if problem exists
        problem_result = await db.execute(
            select(Problem).where(Problem.id == problem_id)
        )
        problem = problem_result.scalar_one_or_none()
        
        if not problem:
            return {"error": "Problem not found", "problem_id": problem_id}
        
        # Get submissions to scan
        query = select(Submission).where(
            and_(
                Submission.problem_id == problem_id,
                Submission.status == SubmissionStatus.ACCEPTED
            )
        )
        
        if submission_ids:
            query = query.where(Submission.id.in_(submission_ids))
        
        result = await db.execute(query)
        submissions = result.scalars().all()
        
        if len(submissions) < 2:
            return {
                "problem_id": problem_id,
                "submissions_scanned": len(submissions),
                "pairs_checked": 0,
                "reports_created": 0,
                "message": "Need at least 2 submissions"
            }
        
        # Get user info
        user_ids = list(set(s.user_id for s in submissions))
        users_result = await db.execute(
            select(User.id, User.username).where(User.id.in_(user_ids))
        )
        user_map = {u[0]: u[1] for u in users_result}
        
        # Prepare submissions for detection
        submission_data = [
            {
                "id": sub.id,
                "code": sub.code,
                "user_id": sub.user_id,
                "username": user_map.get(sub.user_id, "Unknown"),
                "status": sub.status.value
            }
            for sub in submissions
        ]
        
        # Run plagiarism detection
        logger.info(f"Scanning {len(submission_data)} submissions for problem {problem_id}")
        reports = await plagiarism_service.detect_plagiarism(
            submissions=submission_data,
            threshold=threshold
        )
        
        # Save reports to database
        created_count = 0
        updated_count = 0
        high_risk_alerts = []
        
        for report in reports:
            existing = await db.execute(
                select(PlagiarismReport).where(
                    and_(
                        PlagiarismReport.problem_id == problem_id,
                        PlagiarismReport.submission_id_1 == report["submission_id_1"],
                        PlagiarismReport.submission_id_2 == report["submission_id_2"]
                    )
                )
            )
            existing_report = existing.scalar_one_or_none()
            
            similarity = report["similarity_score"]
            
            # Determine plagiarism level
            if similarity >= 0.85:
                level = PlagiarismLevel.VERY_HIGH
            elif similarity >= 0.7:
                level = PlagiarismLevel.HIGH
            elif similarity >= 0.5:
                level = PlagiarismLevel.MEDIUM
            elif similarity >= 0.3:
                level = PlagiarismLevel.LOW
            else:
                level = PlagiarismLevel.NONE
            
            # Track high risk
            if similarity >= 0.7:
                high_risk_alerts.append({
                    "submission_id_1": report["submission_id_1"],
                    "submission_id_2": report["submission_id_2"],
                    "similarity": similarity,
                    "level": level.value
                })
            
            if existing_report:
                existing_report.similarity_score = similarity
                existing_report.level = level
                existing_report.structure_similarity = report.get("structure_similarity")
                existing_report.token_similarity = report.get("token_similarity")
                existing_report.report_data = {
                    "method": report.get("method", "ast_similarity"),
                    "scanned_at": _utc_now().isoformat(),
                    "matched_nodes": report.get("matched_nodes")
                }
                updated_count += 1
            else:
                sub1 = next((s for s in submissions if s.id == report["submission_id_1"]), None)
                sub2 = next((s for s in submissions if s.id == report["submission_id_2"]), None)
                
                new_report = PlagiarismReport(
                    problem_id=problem_id,
                    submission_id_1=report["submission_id_1"],
                    submission_id_2=report["submission_id_2"],
                    user_id_1=sub1.user_id if sub1 else None,
                    user_id_2=sub2.user_id if sub2 else None,
                    similarity_score=similarity,
                    structure_similarity=report.get("structure_similarity"),
                    token_similarity=report.get("token_similarity"),
                    level=level,
                    report_data={
                        "method": report.get("method", "ast_similarity"),
                        "scanned_at": _utc_now().isoformat(),
                        "matched_nodes": report.get("matched_nodes")
                    },
                    detected_at=_utc_now()
                )
                db.add(new_report)
                created_count += 1
        
        await db.commit()
        
        # Send WebSocket notifications for high risk cases
        if high_risk_alerts:
            teacher_result = await db.execute(
                select(User.id).where(User.role == UserRole.TEACHER)
            )
            teacher_ids = [row[0] for row in teacher_result]
            
            for alert in high_risk_alerts:
                # ✅ Gọi phương thức an toàn
                try:
                    await ws_manager.broadcast_to_teachers(
                        teacher_ids,
                        {
                            "type": "plagiarism_alert",
                            "data": {
                                "problem_id": problem_id,
                                "problem_title": problem.title,
                                "similarity_score": alert["similarity"],
                                "level": alert["level"]
                            }
                        }
                    )
                except Exception as e:
                    logger.warning(f"Failed to send WebSocket alert: {e}")
        
        # Cache results
        cache_key = f"plagiarism:problem:{problem_id}"
        await redis_client.set(
            cache_key,
            {
                "problem_id": problem_id,
                "problem_title": problem.title,
                "total_reports": created_count + updated_count,
                "last_scanned": _utc_now().isoformat(),
                "high_risk_count": len([r for r in reports if r["similarity_score"] >= 0.7]),
                "medium_risk_count": len([r for r in reports if 0.5 <= r["similarity_score"] < 0.7]),
                "low_risk_count": len([r for r in reports if 0.3 <= r["similarity_score"] < 0.5])
            },
            expire=3600
        )
        
        logger.info(
            f"✅ Plagiarism scan completed for problem {problem_id}: "
            f"{created_count} new, {updated_count} updated, {len(high_risk_alerts)} high risk"
        )
        
        return {
            "problem_id": problem_id,
            "problem_title": problem.title,
            "submissions_scanned": len(submissions),
            "pairs_checked": len(reports),
            "reports_created": created_count,
            "reports_updated": updated_count,
            "high_risk": len([r for r in reports if r["similarity_score"] >= 0.7]),
            "medium_risk": len([r for r in reports if 0.5 <= r["similarity_score"] < 0.7]),
            "low_risk": len([r for r in reports if 0.3 <= r["similarity_score"] < 0.5]),
            "alerts_sent": len(high_risk_alerts),
            "scanned_at": _utc_now().isoformat()
        }


@celery_app.task(
    name="periodic_plagiarism_scan",
    queue="plagiarism",
    max_retries=1,
    time_limit=1800
)
def periodic_plagiarism_scan() -> Dict[str, Any]:
    """Periodic plagiarism scan for all problems."""
    logger.info("🔄 Starting periodic plagiarism scan")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(_periodic_scan_async())
        return result
    except Exception as e:
        logger.error(f"Periodic scan failed: {e}")
        return {"error": str(e), "status": "failed"}
    finally:
        loop.close()


async def _periodic_scan_async() -> Dict[str, Any]:
    """Async periodic scan."""
    
    async with AsyncSessionLocal() as db:
        cutoff_time = _utc_now() - timedelta(hours=24)
        
        result = await db.execute(
            select(Problem).where(
                Problem.total_submissions > 0,
                Problem.is_deleted == False
            )
        )
        problems = result.scalars().all()
        
        scan_results = []
        successful_scans = 0
        failed_scans = 0
        
        for problem in problems:
            try:
                last_scan_key = f"plagiarism:last_scan:{problem.id}"
                last_scan = await redis_client.get(last_scan_key)
                
                query = select(Submission).where(
                    and_(
                        Submission.problem_id == problem.id,
                        Submission.status == SubmissionStatus.ACCEPTED
                    )
                )
                
                if last_scan:
                    try:
                        last_scan_dt = datetime.fromisoformat(last_scan.replace('Z', '+00:00'))
                        query = query.where(Submission.submitted_at > last_scan_dt)
                    except (ValueError, TypeError):
                        query = query.where(Submission.submitted_at > cutoff_time)
                else:
                    query = query.where(Submission.submitted_at > cutoff_time)
                
                sub_result = await db.execute(query)
                new_submissions = sub_result.scalars().all()
                
                if len(new_submissions) >= 2:
                    result = await _scan_plagiarism_async(
                        problem.id,
                        [s.id for s in new_submissions],
                        threshold=0.5
                    )
                    scan_results.append(result)
                    successful_scans += 1
                    await redis_client.set(last_scan_key, _utc_now().isoformat(), expire=86400)
                else:
                    logger.debug(f"Problem {problem.id}: only {len(new_submissions)} new submissions")
                
            except Exception as e:
                logger.error(f"Error scanning problem {problem.id}: {e}")
                scan_results.append({"problem_id": problem.id, "error": str(e)})
                failed_scans += 1
        
        return {
            "total_problems_scanned": len(problems),
            "successful_scans": successful_scans,
            "failed_scans": failed_scans,
            "results": scan_results,
            "scanned_at": _utc_now().isoformat()
        }


@celery_app.task(
    name="compare_two_submissions",
    queue="plagiarism",
    time_limit=60
)
def compare_two_submissions(submission_id_1: int, submission_id_2: int) -> Dict[str, Any]:
    """Compare two submissions directly."""
    logger.info(f"🔍 Comparing submissions {submission_id_1} and {submission_id_2}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(_compare_async(submission_id_1, submission_id_2))
        return result
    finally:
        loop.close()


async def _compare_async(submission_id_1: int, submission_id_2: int) -> Dict[str, Any]:
    """Async comparison."""
    
    async with AsyncSessionLocal() as db:
        result1 = await db.execute(
            select(Submission, User.username)
            .join(User, Submission.user_id == User.id)
            .where(Submission.id == submission_id_1)
        )
        result2 = await db.execute(
            select(Submission, User.username)
            .join(User, Submission.user_id == User.id)
            .where(Submission.id == submission_id_2)
        )
        
        row1 = result1.first()
        row2 = result2.first()
        
        if not row1 or not row2:
            return {"error": "One or both submissions not found"}
        
        sub1, username1 = row1
        sub2, username2 = row2
        
        # ✅ Sử dụng phương thức có sẵn
        from difflib import SequenceMatcher
        similarity = SequenceMatcher(None, sub1.code, sub2.code).ratio()
        
        return {
            "submission_id_1": submission_id_1,
            "submission_id_2": submission_id_2,
            "username_1": username1,
            "username_2": username2,
            "similarity": similarity,
            "similarity_percentage": round(similarity * 100, 2),
            "level": "high" if similarity >= 0.7 else "medium" if similarity >= 0.5 else "low",
            "is_plagiarized": similarity >= 0.7,
            "compared_at": _utc_now().isoformat()
        }


@celery_app.task(
    name="compare_plagiarism_methods",
    queue="plagiarism",
    time_limit=600
)
def compare_plagiarism_methods(problem_id: int, sample_size: int = 50) -> Dict[str, Any]:
    """Compare AST-based vs Text-based plagiarism detection (PI 3.2)."""
    logger.info(f"📊 Comparing plagiarism methods for problem {problem_id}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(_compare_methods_async(problem_id, sample_size))
        return result
    finally:
        loop.close()


async def _compare_methods_async(problem_id: int, sample_size: int = 50) -> Dict[str, Any]:
    """Async method comparison."""
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Submission)
            .where(
                and_(
                    Submission.problem_id == problem_id,
                    Submission.status == SubmissionStatus.ACCEPTED
                )
            )
            .limit(sample_size)
        )
        submissions = result.scalars().all()
        
        if len(submissions) < 2:
            return {
                "error": f"Need at least 2 submissions, got {len(submissions)}",
                "problem_id": problem_id
            }
        
        submission_data = [
            {"id": s.id, "code": s.code, "user_id": s.user_id}
            for s in submissions
        ]
        
        # ✅ Sử dụng phương thức compare_methods
        comparison = await plagiarism_service.compare_methods(
            submissions=submission_data,
            threshold=0.7
        )
        
        # Cache results
        cache_key = f"plagiarism:method_comparison:{problem_id}"
        await redis_client.set(
            cache_key,
            {
                "problem_id": problem_id,
                "comparison": comparison,
                "generated_at": _utc_now().isoformat()
            },
            expire=86400
        )
        
        return {
            "problem_id": problem_id,
            "sample_size": len(submissions),
            "comparison": comparison,
            "generated_at": _utc_now().isoformat()
        }


print("=" * 60)
print("✅ PLAGIARISM WORKER LOADED SUCCESSFULLY")
print("=" * 60)