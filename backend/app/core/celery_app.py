# backend/app/core/celery_app.py

from typing import Optional, List, Dict, Any
from functools import wraps

from celery import Celery, Task
from celery.schedules import crontab
from kombu import Queue, Exchange
import logging
import asyncio
from datetime import datetime, timezone

# from app.config import settings  # TẠM COMMENT - sẽ tạo sau

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


# ================= TEMPORARY SETTINGS (until config.py is created) =================
class TempSettings:
    CELERY_BROKER_URL = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND = "redis://localhost:6379/1"
    CELERY_TASK_TRACK_STARTED = True
    CELERY_TASK_TIME_LIMIT = 60  # 60 seconds
    REDIS_URL = "redis://localhost:6379/0"

settings = TempSettings()


def _get_soft_time_limit() -> int:
    """Ensure soft time limit is valid and less than hard time limit."""
    hard_limit = int(settings.CELERY_TASK_TIME_LIMIT)
    if hard_limit <= 1:
        return 1
    return max(hard_limit - 5, 1)


# ================= CUSTOM TASK CLASS WITH CALLBACKS =================
class JudgeTask(Task):
    """Custom task class with callbacks for judge operations."""
    
    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds."""
        submission_id = args[0] if args else None
        logger.info(f"✅ Task {task_id} succeeded for submission {submission_id}")
        
        # Trigger plagiarism scan after successful judging
        if submission_id:
            try:
                celery_app.send_task(
                    "app.workers.plagiarism_worker.scan_single_submission",
                    args=[submission_id],
                    queue="plagiarism",
                )
                logger.debug(f"Triggered plagiarism scan for submission {submission_id}")
            except Exception as e:
                logger.error(f"Failed to trigger plagiarism scan: {e}")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails."""
        submission_id = args[0] if args else None
        logger.error(f"❌ Task {task_id} failed for submission {submission_id}: {exc}")
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried."""
        submission_id = args[0] if args else None
        logger.warning(f"🔄 Task {task_id} retrying for submission {submission_id}: {exc}")


class PlagiarismTask(Task):
    """Custom task class for plagiarism detection."""
    
    def on_success(self, retval, task_id, args, kwargs):
        problem_id = args[0] if args else None
        logger.info(f"✅ Plagiarism scan completed for problem {problem_id}")


# ================= CREATE CELERY APP =================
celery_app = Celery(
    "onlinejudge",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.judge_worker",
        "app.workers.plagiarism_worker",
    ],
)

# ================= CONFIGURE CELERY =================
celery_app.conf.update(
    # ================= TASK SETTINGS =================
    task_track_started=settings.CELERY_TASK_TRACK_STARTED,
    task_time_limit=int(settings.CELERY_TASK_TIME_LIMIT),
    task_soft_time_limit=_get_soft_time_limit(),
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_ignore_result=False,
    task_store_errors_even_if_ignored=True,

    # Retry defaults
    task_default_retry_delay=5,
    task_annotations={
        "app.workers.judge_worker.judge_submission": {
            "max_retries": 3,
            "rate_limit": "10/m",
        },
        "app.workers.plagiarism_worker.scan_plagiarism": {
            "max_retries": 2,
            "rate_limit": "5/m",
        },
        "*": {
            "max_retries": 3,
        }
    },

    # ================= SERIALIZATION =================
    accept_content=["json"],
    task_serializer="json",
    result_serializer="json",
    result_accept_content=["json"],

    # ================= WORKER SETTINGS =================
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    worker_max_memory_per_child=200000,

    # ================= RESULT SETTINGS =================
    result_expires=3600,
    result_backend_transport_options={
        "retry_policy": {
            "timeout": 5.0,
            "max_retries": 3,
        }
    },

    # ================= QUEUE SETTINGS =================
    task_queues=(
        Queue("judge", Exchange("judge"), routing_key="judge", queue_arguments={"x-max-priority": 10}),
        Queue("plagiarism", Exchange("plagiarism"), routing_key="plagiarism"),
        Queue("notification", Exchange("notification"), routing_key="notification"),
        Queue("cleanup", Exchange("cleanup"), routing_key="cleanup"),
        Queue("default", Exchange("default"), routing_key="default"),
    ),
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",

    # ================= ROUTING =================
    task_routes={
        "app.workers.judge_worker.judge_submission": {
            "queue": "judge",
            "priority": 10,
        },
        "app.workers.judge_worker.rejudge_submission": {
            "queue": "judge",
            "priority": 5,
        },
        "app.workers.plagiarism_worker.scan_plagiarism": {
            "queue": "plagiarism",
        },
        "app.workers.plagiarism_worker.scan_single_submission": {
            "queue": "plagiarism",
        },
    },

    # ================= BEAT SCHEDULE =================
    beat_schedule={
        "periodic-plagiarism-scan": {
            "task": "app.workers.plagiarism_worker.periodic_plagiarism_scan",
            "schedule": crontab(hour="*/6", minute="0"),
            "options": {"queue": "plagiarism", "expires": 300},
        },
        "cleanup-pending-submissions": {
            "task": "app.workers.judge_worker.cleanup_pending_submissions",
            "schedule": crontab(minute="*/30"),
            "options": {"queue": "cleanup"},
        },
    },

    # ================= TIMEZONE =================
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,

    # ================= LOGGING =================
    worker_redirect_stdouts=False,
    worker_hijack_root_logger=False,

    # ================= MONITORING =================
    task_send_sent_event=True,
    task_send_received_event=True,
    worker_send_task_events=True,
)

# ================= SSL CONFIGURATION =================
if hasattr(settings, 'REDIS_URL') and settings.REDIS_URL.startswith("rediss://"):
    celery_app.conf.broker_use_ssl = {"ssl_cert_reqs": "CERT_REQUIRED"}
    celery_app.conf.redis_backend_use_ssl = {"ssl_cert_reqs": "CERT_REQUIRED"}


# ================= TASK SENDER FUNCTIONS =================
def send_judge_task(
    submission_id: int, 
    priority: int = 5,
    countdown: int = 0
) -> str:
    """Send a submission to judge queue."""
    try:
        result = celery_app.send_task(
            "app.workers.judge_worker.judge_submission",
            args=[submission_id],
            queue="judge",
            priority=priority,
            countdown=countdown,
        )
        logger.info(f"📤 Sent judge task for submission {submission_id}, task_id={result.id}")
        return result.id
    except Exception as exc:
        logger.exception("Failed to send judge task for submission %s", submission_id)
        raise RuntimeError(f"Failed to send judge task: {exc}") from exc


def send_rejudge_task(
    submission_id: int,
    priority: int = 5
) -> str:
    """Send a rejudge task."""
    try:
        result = celery_app.send_task(
            "app.workers.judge_worker.rejudge_submission",
            args=[submission_id],
            queue="judge",
            priority=priority,
        )
        logger.info(f"📤 Sent rejudge task for submission {submission_id}, task_id={result.id}")
        return result.id
    except Exception as exc:
        logger.exception("Failed to send rejudge task for submission %s", submission_id)
        raise RuntimeError(f"Failed to send rejudge task: {exc}") from exc


def send_plagiarism_scan_task(
    problem_id: int,
    submission_ids: Optional[List[int]] = None,
    threshold: float = 0.7
) -> str:
    """Send a plagiarism scan task."""
    try:
        result = celery_app.send_task(
            "app.workers.plagiarism_worker.scan_plagiarism",
            args=[problem_id, submission_ids, threshold],
            queue="plagiarism",
        )
        logger.info(f"📤 Sent plagiarism task for problem {problem_id}, task_id={result.id}")
        return result.id
    except Exception as exc:
        logger.exception("Failed to send plagiarism task for problem %s", problem_id)
        raise RuntimeError(f"Failed to send plagiarism task: {exc}") from exc


def send_single_plagiarism_scan_task(
    submission_id: int,
    threshold: float = 0.7
) -> str:
    """Send a single submission plagiarism scan task."""
    try:
        result = celery_app.send_task(
            "app.workers.plagiarism_worker.scan_single_submission",
            args=[submission_id, threshold],
            queue="plagiarism",
        )
        logger.info(f"📤 Sent single plagiarism scan task for submission {submission_id}, task_id={result.id}")
        return result.id
    except Exception as exc:
        logger.exception("Failed to send single plagiarism scan task for submission %s", submission_id)
        raise RuntimeError(f"Failed to send single plagiarism scan task: {exc}") from exc


def send_batch_judge_task(
    submission_ids: List[int],
    priority: int = 3
) -> str:
    """Send multiple submissions to judge queue (batch)."""
    try:
        result = celery_app.send_task(
            "app.workers.judge_worker.batch_judge_submissions",
            args=[submission_ids],
            queue="judge",
            priority=priority,
        )
        logger.info(f"📤 Sent batch judge task for {len(submission_ids)} submissions, task_id={result.id}")
        return result.id
    except Exception as exc:
        logger.exception("Failed to send batch judge task")
        raise RuntimeError(f"Failed to send batch judge task: {exc}") from exc


# ================= TASK STATUS & MONITORING =================
class TaskStatus:
    PENDING = "PENDING"
    STARTED = "STARTED"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    RETRY = "RETRY"
    REVOKED = "REVOKED"


def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get detailed status of a Celery task."""
    task = celery_app.AsyncResult(task_id)
    
    result = {
        "task_id": task_id,
        "status": task.status,
        "ready": task.ready(),
        "successful": task.successful() if task.ready() else None,
        "failed": task.failed() if task.ready() else None,
        "result": task.result if task.successful() else None,
        "error": str(task.info) if task.failed() else None,
        "traceback": task.traceback if task.failed() else None,
    }
    
    if hasattr(task, "info") and isinstance(task.info, dict):
        if "current" in task.info:
            result["progress"] = task.info.get("current", 0)
            result["total"] = task.info.get("total", 0)
            result["percent"] = (result["progress"] / result["total"] * 100) if result["total"] else 0
    
    return result


def get_task_result(task_id: str, timeout: float = 10.0) -> Optional[Any]:
    """Get task result, waiting for completion if needed."""
    task = celery_app.AsyncResult(task_id)
    try:
        return task.get(timeout=timeout)
    except Exception as e:
        logger.error(f"Failed to get task result: {e}")
        return None


def revoke_task(task_id: str, terminate: bool = False) -> bool:
    """Revoke a running task."""
    try:
        celery_app.control.revoke(task_id, terminate=terminate)
        logger.info(f"Revoked task {task_id}, terminate={terminate}")
        return True
    except Exception as e:
        logger.error(f"Failed to revoke task {task_id}: {e}")
        return False


# ================= WORKER MANAGEMENT =================
def ping_workers(timeout: float = 1.0) -> List[Dict[str, Any]]:
    """Check whether Celery workers are alive."""
    try:
        response = celery_app.control.ping(timeout=timeout)
        if response:
            logger.info(f"✅ {len(response)} worker(s) available")
            return response
        else:
            logger.warning("⚠️ No workers available")
            return []
    except Exception as exc:
        logger.exception("Failed to ping Celery workers")
        return []


def get_active_queues() -> List[str]:
    """Get list of active queues."""
    try:
        inspector = celery_app.control.inspect()
        stats = inspector.stats()
        if not stats:
            return []
        
        queues = set()
        for worker, worker_stats in stats.items():
            if "queues" in worker_stats:
                for queue in worker_stats["queues"]:
                    queues.add(queue)
        return list(queues)
    except Exception as e:
        logger.error(f"Failed to get active queues: {e}")
        return []


def get_queue_length(queue_name: str) -> int:
    """Get approximate queue length (requires Redis broker)."""
    try:
        from redis import Redis
        redis_client = Redis.from_url(settings.CELERY_BROKER_URL, decode_responses=True)
        length = redis_client.llen(queue_name)
        redis_client.close()
        return length
    except Exception as e:
        logger.error(f"Failed to get queue length for {queue_name}: {e}")
        return -1


def flush_queue(queue_name: str) -> int:
    """Flush all tasks from a queue."""
    try:
        from redis import Redis
        redis_client = Redis.from_url(settings.CELERY_BROKER_URL, decode_responses=True)
        count = redis_client.delete(queue_name)
        redis_client.close()
        logger.info(f"Flushed {count} tasks from queue {queue_name}")
        return count
    except Exception as e:
        logger.error(f"Failed to flush queue {queue_name}: {e}")
        return 0


# ================= HEALTH CHECK =================
def check_celery_health() -> Dict[str, Any]:
    """Comprehensive health check for Celery."""
    workers = ping_workers(timeout=2.0)
    
    queue_status = {}
    for queue in ["judge", "plagiarism", "notification", "cleanup", "default"]:
        length = get_queue_length(queue)
        queue_status[queue] = length if length >= 0 else "unknown"
    
    return {
        "status": "healthy" if workers else "degraded",
        "workers": len(workers),
        "worker_details": workers,
        "queues": queue_status,
        "timestamp": _utc_now().isoformat(),
    }


# ================= DEVELOPMENT HELPERS =================
def run_worker(
    queues: List[str] = None,
    concurrency: int = 4,
    pool: str = "gevent"
) -> None:
    """Run Celery worker for development."""
    if queues is None:
        queues = ["judge", "plagiarism", "notification", "cleanup", "default"]
    
    celery_app.worker_main([
        "worker",
        "--loglevel=info",
        f"--pool={pool}",
        f"--concurrency={concurrency}",
        f"--queues={','.join(queues)}",
        "--without-gossip",
        "--without-mingle",
        "--without-heartbeat",
    ])


def run_beat() -> None:
    """Run Celery beat scheduler for development."""
    celery_app.start([
        "celery",
        "beat",
        "--loglevel=info",
        "--max-interval=60",
    ])


def run_flower(port: int = 5555) -> None:
    """Run Flower monitoring tool."""
    try:
        from flower.command import FlowerCommand
        FlowerCommand().execute_from_commandline([
            "flower",
            f"--port={port}",
            f"--broker={settings.CELERY_BROKER_URL}",
        ])
    except ImportError:
        logger.error("Flower not installed. Run: pip install flower")
        raise


# ================= EXPORTS =================
__all__ = [
    "celery_app",
    "send_judge_task",
    "send_rejudge_task",
    "send_plagiarism_scan_task",
    "send_single_plagiarism_scan_task",
    "send_batch_judge_task",
    "get_task_status",
    "get_task_result",
    "revoke_task",
    "ping_workers",
    "get_active_queues",
    "get_queue_length",
    "flush_queue",
    "check_celery_health",
    "TaskStatus",
    "run_worker",
    "run_beat",
    "run_flower",
]


print("=" * 60)
print("✅ CELERY APP LOADED SUCCESSFULLY")
print(f"   Broker: {settings.CELERY_BROKER_URL}")
print(f"   Backend: {settings.CELERY_RESULT_BACKEND}")
print("=" * 60)