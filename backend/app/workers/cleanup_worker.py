# backend/app/workers/cleanup_worker.py

"""
Cleanup worker for periodic tasks.

Handles:
- Cleaning old submission results
- Removing expired tokens
- Cleaning up orphaned containers
- Archiving old logs
- Generating daily statistics
"""

import logging
import asyncio  # ✅ THÊM IMPORT NÀY
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List

from sqlalchemy import select, delete, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.core.redis_client import redis_client
from app.models.submission import Submission, SubmissionStatus
from app.models.user import User
from app.models.plagiarism_report import PlagiarismReport

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ================= CLEANUP OLD SUBMISSIONS =================

@celery_app.task(
    name="cleanup_old_submissions",
    queue="cleanup",
    time_limit=600,
    soft_time_limit=540,
    max_retries=2
)
def cleanup_old_submissions(days_to_keep: int = 90) -> Dict[str, Any]:
    """
    Clean up old submissions (soft delete or archive).
    
    Args:
        days_to_keep: Number of days to keep submissions
    
    Returns:
        Dictionary with cleanup statistics
    """
    logger.info(f"🧹 Cleaning up submissions older than {days_to_keep} days")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            cutoff_date = _utc_now() - timedelta(days=days_to_keep)
            
            # Get old submissions
            result = await db.execute(
                select(Submission).where(
                    and_(
                        Submission.submitted_at < cutoff_date,
                        Submission.status == SubmissionStatus.ACCEPTED
                    )
                )
            )
            old_submissions = result.scalars().all()
            
            # Count before deletion
            total_before = len(old_submissions)
            
            # Soft delete or archive (for now, just log)
            for submission in old_submissions:
                logger.debug(f"Would clean submission {submission.id} from {submission.submitted_at}")
            
            # Delete old submissions (optional - be careful!)
            # result = await db.execute(
            #     delete(Submission).where(
            #         and_(
            #             Submission.submitted_at < cutoff_date,
            #             Submission.status != SubmissionStatus.ACCEPTED
            #         )
            #     )
            # )
            # deleted_count = result.rowcount
            # await db.commit()
            
            # For now, just return count
            return {
                "total_old_submissions": total_before,
                "cutoff_date": cutoff_date.isoformat(),
                "days_to_keep": days_to_keep
            }
    
    try:
        result = loop.run_until_complete(_cleanup())
        loop.close()
        logger.info(f"✅ Cleanup old submissions completed: {result}")
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Failed to cleanup old submissions: {e}")
        return {"status": "failed", "error": str(e)}
    finally:
        if not loop.is_closed():
            loop.close()


# ================= CLEANUP OLD PLAGIARISM REPORTS =================

@celery_app.task(
    name="cleanup_old_plagiarism_reports",
    queue="cleanup",
    time_limit=300,
    soft_time_limit=270
)
def cleanup_old_plagiarism_reports(days_to_keep: int = 180) -> Dict[str, Any]:
    """
    Clean up old plagiarism reports.
    
    Args:
        days_to_keep: Number of days to keep reports
    
    Returns:
        Dictionary with cleanup statistics
    """
    logger.info(f"🧹 Cleaning up plagiarism reports older than {days_to_keep} days")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            cutoff_date = _utc_now() - timedelta(days=days_to_keep)
            
            # Get old reports
            result = await db.execute(
                select(PlagiarismReport).where(
                    and_(
                        PlagiarismReport.detected_at < cutoff_date,
                        PlagiarismReport.is_reviewed == True,
                        PlagiarismReport.similarity_score < 0.5  # Only low-risk
                    )
                )
            )
            old_reports = result.scalars().all()
            total_before = len(old_reports)
            
            # Delete old reports
            if total_before > 0:
                await db.execute(
                    delete(PlagiarismReport).where(
                        and_(
                            PlagiarismReport.detected_at < cutoff_date,
                            PlagiarismReport.is_reviewed == True,
                            PlagiarismReport.similarity_score < 0.5
                        )
                    )
                )
                await db.commit()
                logger.info(f"Deleted {total_before} old plagiarism reports")
            
            return {
                "deleted_reports": total_before,
                "cutoff_date": cutoff_date.isoformat(),
                "days_to_keep": days_to_keep
            }
    
    try:
        result = loop.run_until_complete(_cleanup())
        loop.close()
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Failed to cleanup old plagiarism reports: {e}")
        return {"status": "failed", "error": str(e)}
    finally:
        if not loop.is_closed():
            loop.close()


# ================= CLEANUP EXPIRED TOKENS =================

@celery_app.task(
    name="cleanup_expired_tokens",
    queue="cleanup",
    time_limit=300
)
def cleanup_expired_tokens() -> Dict[str, Any]:
    """
    Clean up expired password reset tokens from database.
    """
    logger.info("🧹 Cleaning up expired tokens")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            now = _utc_now()
            
            result = await db.execute(
                select(User).where(
                    and_(
                        User.reset_token.isnot(None),
                        User.reset_token_expires < now
                    )
                )
            )
            users_with_expired_tokens = result.scalars().all()
            
            updated_count = 0
            for user in users_with_expired_tokens:
                user.reset_token = None
                user.reset_token_expires = None
                updated_count += 1
            
            await db.commit()
            
            return {"cleaned_tokens": updated_count}
    
    try:
        result = loop.run_until_complete(_cleanup())
        loop.close()
        logger.info(f"✅ Cleaned {result['cleaned_tokens']} expired tokens")
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Failed to cleanup expired tokens: {e}")
        return {"status": "failed", "error": str(e)}
    finally:
        if not loop.is_closed():
            loop.close()


# ================= CLEANUP OLD SUBMISSION CACHE =================

@celery_app.task(
    name="cleanup_old_submission_cache",
    queue="cleanup",
    time_limit=300
)
def cleanup_old_submission_cache() -> Dict[str, Any]:
    """
    Clean up old submission results from Redis cache.
    """
    logger.info("🧹 Cleaning up old submission cache in Redis")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _cleanup():
        try:
            # Pattern for submission cache keys
            pattern = "submission:*:result"
            
            # Get all keys matching pattern
            keys = await redis_client.client.keys(pattern)
            
            deleted_count = 0
            for key in keys:
                # Check TTL and delete if expired
                ttl = await redis_client.ttl(key)
                if ttl <= 0:
                    await redis_client.delete(key)
                    deleted_count += 1
            
            return {"deleted_keys": deleted_count, "total_keys_found": len(keys)}
        except Exception as e:
            logger.error(f"Redis cleanup error: {e}")
            return {"deleted_keys": 0, "total_keys_found": 0, "error": str(e)}
    
    try:
        result = loop.run_until_complete(_cleanup())
        loop.close()
        logger.info(f"✅ Cleaned {result['deleted_keys']} old cache keys")
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Failed to cleanup old submission cache: {e}")
        return {"status": "failed", "error": str(e)}
    finally:
        if not loop.is_closed():
            loop.close()


# ================= GENERATE DAILY STATISTICS =================

@celery_app.task(
    name="generate_daily_stats",
    queue="cleanup",
    time_limit=600,
    soft_time_limit=540
)
def generate_daily_stats(target_date: str = None) -> Dict[str, Any]:
    """
    Generate daily statistics for the system.
    
    Args:
        target_date: ISO date string (YYYY-MM-DD), defaults to yesterday
    
    Returns:
        Dictionary with daily statistics
    """
    if target_date:
        date_obj = datetime.fromisoformat(target_date)
    else:
        date_obj = _utc_now() - timedelta(days=1)
    
    date_str = date_obj.strftime("%Y-%m-%d")
    start_date = datetime(date_obj.year, date_obj.month, date_obj.day, tzinfo=timezone.utc)
    end_date = start_date + timedelta(days=1)
    
    logger.info(f"📊 Generating daily stats for {date_str}")
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def _generate_stats():
        async with AsyncSessionLocal() as db:
            # Submissions count
            total_submissions_result = await db.execute(
                select(func.count(Submission.id)).where(
                    and_(
                        Submission.submitted_at >= start_date,
                        Submission.submitted_at < end_date
                    )
                )
            )
            total_submissions = total_submissions_result.scalar() or 0
            
            # Accepted submissions
            accepted_submissions_result = await db.execute(
                select(func.count(Submission.id)).where(
                    and_(
                        Submission.submitted_at >= start_date,
                        Submission.submitted_at < end_date,
                        Submission.status == SubmissionStatus.ACCEPTED
                    )
                )
            )
            accepted_submissions = accepted_submissions_result.scalar() or 0
            
            # New users
            new_users_result = await db.execute(
                select(func.count(User.id)).where(
                    and_(
                        User.created_at >= start_date,
                        User.created_at < end_date
                    )
                )
            )
            new_users = new_users_result.scalar() or 0
            
            # Active users (submitted at least one submission)
            active_users_result = await db.execute(
                select(func.count(func.distinct(Submission.user_id))).where(
                    and_(
                        Submission.submitted_at >= start_date,
                        Submission.submitted_at < end_date
                    )
                )
            )
            active_users = active_users_result.scalar() or 0
            
            # New plagiarism reports
            new_plagiarism_result = await db.execute(
                select(func.count(PlagiarismReport.id)).where(
                    and_(
                        PlagiarismReport.detected_at >= start_date,
                        PlagiarismReport.detected_at < end_date
                    )
                )
            )
            new_plagiarism = new_plagiarism_result.scalar() or 0
            
            # Cache stats in Redis
            stats_key = f"stats:daily:{date_str}"
            stats_data = {
                "date": date_str,
                "total_submissions": total_submissions,
                "accepted_submissions": accepted_submissions,
                "acceptance_rate": round(accepted_submissions / total_submissions * 100, 2) if total_submissions > 0 else 0,
                "new_users": new_users,
                "active_users": active_users,
                "new_plagiarism_reports": new_plagiarism,
                "generated_at": _utc_now().isoformat()
            }
            
            await redis_client.set(stats_key, stats_data, expire=86400 * 30)  # Keep for 30 days
            
            return stats_data
    
    try:
        stats = loop.run_until_complete(_generate_stats())
        loop.close()
        logger.info(f"✅ Daily stats generated for {date_str}: {stats}")
        return {"status": "success", "stats": stats}
    except Exception as e:
        logger.error(f"Failed to generate daily stats: {e}")
        return {"status": "failed", "error": str(e)}
    finally:
        if not loop.is_closed():
            loop.close()


# ================= CLEANUP ORPHANED CONTAINERS =================

@celery_app.task(
    name="cleanup_orphaned_containers",
    queue="cleanup",
    time_limit=300
)
def cleanup_orphaned_containers() -> Dict[str, Any]:
    """
    Clean up orphaned Docker containers.
    """
    logger.info("🧹 Cleaning up orphaned Docker containers")
    
    try:
        import docker
        from docker.errors import DockerException
        
        client = docker.from_env()
        
        # Get all containers with judge label
        containers = client.containers.list(
            all=True,
            filters={"label": "app=online-judge"}
        )
        
        removed_count = 0
        for container in containers:
            try:
                container.remove(force=True)
                removed_count += 1
                logger.debug(f"Removed container {container.id[:12]}")
            except Exception as e:
                logger.warning(f"Failed to remove container {container.id[:12]}: {e}")
        
        logger.info(f"✅ Removed {removed_count} orphaned containers")
        return {"status": "success", "containers_removed": removed_count}
        
    except ImportError:
        logger.warning("Docker not available, skipping container cleanup")
        return {"status": "skipped", "message": "Docker not available"}
    except DockerException as e:
        logger.error(f"Docker error: {e}")
        return {"status": "failed", "error": str(e)}
    except Exception as e:
        logger.error(f"Failed to cleanup orphaned containers: {e}")
        return {"status": "failed", "error": str(e)}


# ================= RUN ALL CLEANUPS =================

@celery_app.task(
    name="run_all_cleanups",
    queue="cleanup",
    time_limit=1800,
    soft_time_limit=1500
)
def run_all_cleanups() -> Dict[str, Any]:
    """
    Run all cleanup tasks in sequence.
    """
    logger.info("🧹 Running all cleanup tasks")
    
    results = {}
    
    # Run each cleanup task
    tasks = [
        ("cleanup_old_submissions", cleanup_old_submissions),
        ("cleanup_old_plagiarism_reports", cleanup_old_plagiarism_reports),
        ("cleanup_expired_tokens", cleanup_expired_tokens),
        ("cleanup_old_submission_cache", cleanup_old_submission_cache),
        ("cleanup_orphaned_containers", cleanup_orphaned_containers),
    ]
    
    for name, task_func in tasks:
        try:
            result = task_func.delay().get(timeout=300)
            results[name] = result
        except Exception as e:
            logger.error(f"Failed to run {name}: {e}")
            results[name] = {"status": "failed", "error": str(e)}
    
    # Generate daily stats for yesterday
    try:
        stats_result = generate_daily_stats.delay().get(timeout=300)
        results["generate_daily_stats"] = stats_result
    except Exception as e:
        results["generate_daily_stats"] = {"status": "failed", "error": str(e)}
    
    return {
        "status": "completed",
        "timestamp": _utc_now().isoformat(),
        "results": results
    }


print("=" * 60)
print("✅ CLEANUP WORKER LOADED SUCCESSFULLY")
print("   Available tasks:")
print("     - cleanup_old_submissions")
print("     - cleanup_old_plagiarism_reports")
print("     - cleanup_expired_tokens")
print("     - cleanup_old_submission_cache")
print("     - cleanup_orphaned_containers")
print("     - generate_daily_stats")
print("     - run_all_cleanups")
print("=" * 60)