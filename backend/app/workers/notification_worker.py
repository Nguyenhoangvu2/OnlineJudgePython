# backend/app/workers/notification_worker.py

"""
Notification worker for sending real-time notifications.
Handles WebSocket notifications, email alerts, and system announcements.
"""

import logging
import asyncio  # ✅ THÊM IMPORT NÀY
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from celery import Task
from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.core.websocket_manager import ws_manager
from app.core.redis_client import redis_client
from app.models.user import User, UserRole
from app.models.submission import Submission
from app.models.problem import Problem
from app.models.plagiarism_report import PlagiarismReport

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class NotificationTask(Task):
    """Custom task class for notifications."""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails."""
        logger.error(f"❌ Notification task {task_id} failed: {exc}")
    
    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds."""
        logger.debug(f"✅ Notification task {task_id} succeeded")


# ================= WEBHOOK / EMAIL PLACEHOLDERS =================

async def _send_email_async(
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
) -> bool:
    """
    Send email (placeholder - implement with actual email service).
    """
    logger.info(f"📧 Email would be sent to {to_email}: {subject}")
    logger.debug(f"Email body: {body[:200]}...")
    return True


async def _send_webhook_async(
    webhook_url: str,
    payload: Dict[str, Any]
) -> bool:
    """
    Send webhook notification (placeholder).
    """
    logger.info(f"🔗 Webhook would be sent to {webhook_url}")
    logger.debug(f"Webhook payload: {payload}")
    return True


# ================= NOTIFICATION TASKS =================

@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_submission_notification",
    queue="notification",
    max_retries=3,
    default_retry_delay=60
)
def send_submission_notification(
    self,
    submission_id: int,
    user_id: int,
    status: str,
    score: float = 0
) -> Dict[str, Any]:
    """
    Send notification about submission result.
    """
    logger.info(f"📢 Sending submission notification for submission {submission_id}")
    
    loop = None
    try:
        message = {
            "type": "submission_result",
            "data": {
                "submission_id": submission_id,
                "status": status,
                "score": score,
                "timestamp": _utc_now().isoformat()
            }
        }
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(ws_manager.send_to_user(user_id, message))
        
        return {
            "success": True,
            "submission_id": submission_id,
            "user_id": user_id,
            "status": status,
            "sent_at": _utc_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to send submission notification: {e}")
        raise self.retry(exc=e, countdown=60)
    finally:
        if loop and not loop.is_closed():
            loop.close()


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_plagiarism_alert",
    queue="notification",
    max_retries=3,
    default_retry_delay=60
)
def send_plagiarism_alert(
    self,
    problem_id: int,
    report_id: int,
    similarity_score: float,
    teacher_ids: List[int]
) -> Dict[str, Any]:
    """
    Send plagiarism alert to teachers.
    """
    logger.info(f"🚨 Sending plagiarism alert for problem {problem_id}")
    
    loop = None
    try:
        async def _send_alerts():
            async with AsyncSessionLocal() as db:
                problem_result = await db.execute(
                    select(Problem.title).where(Problem.id == problem_id)
                )
                problem_title = problem_result.scalar_one_or_none() or "Unknown"
            
            risk_level = "high" if similarity_score >= 0.7 else "medium"
            message = {
                "type": "plagiarism_alert",
                "data": {
                    "problem_id": problem_id,
                    "problem_title": problem_title,
                    "report_id": report_id,
                    "similarity_score": round(similarity_score * 100, 2),
                    "risk_level": risk_level,
                    "timestamp": _utc_now().isoformat()
                }
            }
            
            for teacher_id in teacher_ids:
                await ws_manager.send_to_user(teacher_id, message)
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_send_alerts())
        
        return {
            "success": True,
            "problem_id": problem_id,
            "report_id": report_id,
            "teachers_notified": len(teacher_ids),
            "sent_at": _utc_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to send plagiarism alert: {e}")
        raise self.retry(exc=e, countdown=60)
    finally:
        if loop and not loop.is_closed():
            loop.close()


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_system_announcement",
    queue="notification"
)
def send_system_announcement(
    self,
    title: str,
    message: str,
    priority: str = "info"
) -> Dict[str, Any]:
    """
    Send system announcement to all connected users.
    """
    logger.info(f"📢 Sending system announcement: {title}")
    
    loop = None
    try:
        announcement = {
            "type": "system_announcement",
            "data": {
                "title": title,
                "message": message,
                "priority": priority,
                "timestamp": _utc_now().isoformat()
            }
        }
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(ws_manager.broadcast_to_all(announcement))
        
        return {
            "success": True,
            "title": title,
            "priority": priority,
            "sent_at": _utc_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to send system announcement: {e}")
        return {"success": False, "error": str(e)}
    finally:
        if loop and not loop.is_closed():
            loop.close()


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_email_notification",
    queue="notification",
    max_retries=3,
    default_retry_delay=60
)
def send_email_notification(
    self,
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
) -> Dict[str, Any]:
    """
    Send email notification.
    """
    logger.info(f"📧 Sending email to {to_email}: {subject}")
    
    loop = None
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_send_email_async(to_email, subject, body, html_body))
        
        return {
            "success": result,
            "to_email": to_email,
            "subject": subject,
            "sent_at": _utc_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        raise self.retry(exc=e, countdown=60)
    finally:
        if loop and not loop.is_closed():
            loop.close()


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_welcome_email",
    queue="notification"
)
def send_welcome_email(self, user_id: int, username: str, email: str) -> Dict[str, Any]:
    """
    Send welcome email to new user.
    """
    logger.info(f"📧 Sending welcome email to {email}")
    
    subject = "Chào mừng bạn đến với Online Judge System"
    body = f"""
Xin chào {username},

Chào mừng bạn đã đăng ký tài khoản trên hệ thống Online Judge!

Hệ thống của chúng tôi cung cấp:
- 🎯 Chấm bài lập trình tự động
- 🔍 Phát hiện đạo văn mã nguồn
- 📊 Dashboard theo dõi tiến độ
- 🏆 Bảng xếp hạng

Để bắt đầu, hãy truy cập: http://localhost:3000

Trân trọng,
Đội ngũ Online Judge
"""
    
    return send_email_notification(email, subject, body)


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_password_reset_email",
    queue="notification"
)
def send_password_reset_email(
    self,
    email: str,
    reset_token: str,
    username: str
) -> Dict[str, Any]:
    """
    Send password reset email.
    """
    logger.info(f"📧 Sending password reset email to {email}")
    
    reset_link = f"http://localhost:3000/reset-password?token={reset_token}"
    
    subject = "Đặt lại mật khẩu - Online Judge"
    body = f"""
Xin chào {username},

Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản của bạn.

Để đặt lại mật khẩu, vui lòng nhấp vào link sau:
{reset_link}

Link này sẽ hết hạn sau 1 giờ.

Nếu bạn không yêu cầu đặt lại mật khẩu, vui lòng bỏ qua email này.

Trân trọng,
Đội ngũ Online Judge
"""
    
    return send_email_notification(email, subject, body)


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="send_verification_email",
    queue="notification"
)
def send_verification_email(self, email: str, token: str, username: str) -> Dict[str, Any]:
    """
    Send email verification email.
    """
    logger.info(f"📧 Sending verification email to {email}")
    
    verify_link = f"http://localhost:3000/verify-email?token={token}"
    
    subject = "Xác thực email - Online Judge"
    body = f"""
Xin chào {username},

Vui lòng xác thực địa chỉ email của bạn để kích hoạt tài khoản.

Nhấp vào link sau để xác thực:
{verify_link}

Link này sẽ hết hạn sau 7 ngày.

Trân trọng,
Đội ngũ Online Judge
"""
    
    return send_email_notification(email, subject, body)


@celery_app.task(
    bind=True,
    base=NotificationTask,
    name="notify_teacher_approval",
    queue="notification"
)
def notify_teacher_approval(self, teacher_id: int, is_approved: bool) -> Dict[str, Any]:
    """
    Notify teacher about account approval status.
    """
    logger.info(f"📧 Sending teacher approval notification for user {teacher_id}")
    
    loop = None
    try:
        async def _get_teacher_info():
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(User.email, User.username).where(User.id == teacher_id)
                )
                return result.first()
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        teacher_info = loop.run_until_complete(_get_teacher_info())
        
        if not teacher_info:
            return {"success": False, "error": "Teacher not found"}
        
        email, username = teacher_info
        
        if is_approved:
            subject = "Tài khoản giảng viên đã được kích hoạt"
            body = f"""
Xin chào {username},

Tài khoản giảng viên của bạn đã được quản trị viên kích hoạt.

Bạn có thể đăng nhập và bắt đầu tạo bài tập, chấm bài cho sinh viên.

Đăng nhập tại: http://localhost:3000

Trân trọng,
Đội ngũ Online Judge
"""
        else:
            subject = "Yêu cầu đăng ký giảng viên bị từ chối"
            body = f"""
Xin chào {username},

Yêu cầu đăng ký tài khoản giảng viên của bạn đã bị từ chối.

Vui lòng liên hệ quản trị viên để biết thêm chi tiết.

Trân trọng,
Đội ngũ Online Judge
"""
        
        return send_email_notification(email, subject, body)
        
    except Exception as e:
        logger.error(f"Failed to send teacher approval notification: {e}")
        return {"success": False, "error": str(e)}
    finally:
        if loop and not loop.is_closed():
            loop.close()


# ================= CLEANUP TASK =================

@celery_app.task(
    name="cleanup_old_notifications",
    queue="cleanup",
    max_retries=1
)
def cleanup_old_notifications() -> Dict[str, Any]:
    """
    Clean up old notifications from Redis.
    """
    logger.info("🧹 Cleaning up old notifications")
    
    loop = None
    try:
        async def _cleanup():
            pattern = "notification:*"
            keys = await redis_client.client.keys(pattern)
            deleted = 0
            for key in keys:
                ttl = await redis_client.ttl(key)
                if ttl <= 0 or ttl > 604800:  # 7 days
                    await redis_client.delete(key)
                    deleted += 1
            return deleted
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        deleted_count = loop.run_until_complete(_cleanup())
        
        logger.info(f"✅ Cleaned up {deleted_count} old notification keys")
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "cleaned_at": _utc_now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup notifications: {e}")
        return {"success": False, "error": str(e)}
    finally:
        if loop and not loop.is_closed():
            loop.close()


print("=" * 60)
print("✅ NOTIFICATION WORKER LOADED SUCCESSFULLY")
print("   Available tasks:")
print("     - send_submission_notification")
print("     - send_plagiarism_alert")
print("     - send_system_announcement")
print("     - send_email_notification")
print("     - send_welcome_email")
print("     - send_password_reset_email")
print("     - send_verification_email")
print("     - notify_teacher_approval")
print("     - cleanup_old_notifications")
print("=" * 60)