# backend/app/core/websocket_manager.py

"""
WebSocket Manager for real-time notifications - Production Ready.
Handles: submission status, plagiarism alerts, leaderboard updates, system notifications
"""

from typing import Dict, List, Set, Optional, Any, Tuple
from fastapi import WebSocket, WebSocketDisconnect
import asyncio
import json
import logging
from datetime import datetime, timezone
from enum import Enum
from collections import defaultdict
import time

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


class NotificationType(str, Enum):
    """Types of WebSocket notifications."""
    SUBMISSION_STATUS = "submission_status"
    SUBMISSION_COMPLETED = "submission_completed"
    PLAGIARISM_ALERT = "plagiarism_alert"
    LEADERBOARD_UPDATE = "leaderboard_update"
    SYSTEM_ANNOUNCEMENT = "system_announcement"
    PROBLEM_UPDATE = "problem_update"
    JUDGE_PROGRESS = "judge_progress"


class ConnectionWrapper:
    """Wrapper for WebSocket connection with queue support."""
    
    def __init__(self, websocket: WebSocket, user_id: int, user_role: str):
        self.websocket = websocket
        self.user_id = user_id
        self.user_role = user_role
        self.message_queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self.send_task: Optional[asyncio.Task] = None
        self.connected_at = _utc_now()
        self.last_heartbeat = _utc_now()
        self.messages_sent = 0
        self.messages_failed = 0
        
    async def start_sender(self):
        """Start background task to send messages from queue."""
        self.send_task = asyncio.create_task(self._sender_loop())
        
    async def _sender_loop(self):
        """Background loop to send queued messages."""
        try:
            while True:
                message = await self.message_queue.get()
                try:
                    await self.websocket.send_json(message)
                    self.messages_sent += 1
                except Exception as e:
                    self.messages_failed += 1
                    logger.error(f"Failed to send message to user {self.user_id}: {e}")
                    raise
                finally:
                    self.message_queue.task_done()
        except asyncio.CancelledError:
            logger.debug(f"Sender task cancelled for user {self.user_id}")
        except Exception as e:
            logger.error(f"Sender loop error for user {self.user_id}: {e}")
            
    async def send(self, message: Dict[str, Any]) -> bool:
        """Queue message for sending."""
        try:
            await self.message_queue.put(message)
            return True
        except asyncio.QueueFull:
            logger.warning(f"Message queue full for user {self.user_id}, dropping message")
            return False
            
    async def stop(self):
        """Stop the sender task."""
        if self.send_task and not self.send_task.done():
            self.send_task.cancel()
            try:
                await self.send_task
            except asyncio.CancelledError:
                pass
                
    def is_alive(self) -> bool:
        """Check if connection is still alive."""
        try:
            return self.websocket.client_state.name == "CONNECTED"
        except:
            return False


class ConnectionManager:
    """
    Production-ready WebSocket connection manager.
    Handles multiple connections with rate limiting, heartbeat monitoring, and backpressure.
    """
    
    # Class attributes for configuration (can be overridden)
    MAX_CONNECTIONS_PER_USER = 5
    MAX_CONNECTIONS_PER_MINUTE = 10
    HEARTBEAT_TIMEOUT = 90  # seconds
    HEARTBEAT_INTERVAL = 30  # seconds
    CLEANUP_INTERVAL = 60  # seconds

    def __init__(self):
        # Active connections: user_id -> list of ConnectionWrapper
        self.active_connections: Dict[int, List[ConnectionWrapper]] = {}
        
        # User roles cache: user_id -> role
        self.user_roles: Dict[int, str] = {}
        
        # Room subscriptions: room_name -> set of user_ids
        self.rooms: Dict[str, Set[int]] = {}
        
        # Rate limiting: user_id -> list of connection timestamps
        self.connection_history: Dict[int, List[float]] = defaultdict(list)
        
        # Locks for thread safety
        self._connection_lock = asyncio.Lock()
        self._room_lock = asyncio.Lock()
        
        # Background tasks
        self._heartbeat_monitor_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # Metrics
        self.total_connections_handled = 0
        self.total_messages_sent = 0
        self.total_errors = 0
        
    async def start_background_tasks(self):
        """Start all background monitoring tasks."""
        if not self._heartbeat_monitor_task:
            self._heartbeat_monitor_task = asyncio.create_task(self._monitor_heartbeats())
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_zombie_connections())
        logger.info("Background monitoring tasks started")
        
    async def stop_background_tasks(self):
        """Stop all background tasks gracefully."""
        tasks = []
        if self._heartbeat_monitor_task:
            self._heartbeat_monitor_task.cancel()
            tasks.append(self._heartbeat_monitor_task)
        if self._cleanup_task:
            self._cleanup_task.cancel()
            tasks.append(self._cleanup_task)
            
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        logger.info("Background monitoring tasks stopped")
        
    # ================= RATE LIMITING =================
    
    def _check_rate_limit(self, user_id: int) -> Tuple[bool, str]:
        """Check if user is rate limited."""
        now = time.time()
        # Clean old entries
        self.connection_history[user_id] = [
            t for t in self.connection_history[user_id] 
            if now - t < 60
        ]
        
        # Check per-minute limit
        if len(self.connection_history[user_id]) >= self.MAX_CONNECTIONS_PER_MINUTE:
            return False, f"Rate limit exceeded: max {self.MAX_CONNECTIONS_PER_MINUTE} connections per minute"
        
        return True, ""
        
    def _record_connection(self, user_id: int):
        """Record connection attempt for rate limiting."""
        self.connection_history[user_id].append(time.time())
        
    # ================= CONNECTION MANAGEMENT =================
    
    async def connect(
        self,
        websocket: WebSocket,
        user_id: int,
        user_role: str = "student"
    ) -> Tuple[bool, Optional[str]]:
        """
        Accept a new WebSocket connection.
        
        Returns:
            Tuple of (success, error_message)
        """
        # Check rate limit
        allowed, error_msg = self._check_rate_limit(user_id)
        if not allowed:
            await websocket.close(code=1008, reason=error_msg)
            return False, error_msg
            
        await websocket.accept()
        
        async with self._connection_lock:
            # Check existing connections count
            existing_conns = len(self.active_connections.get(user_id, []))
            if existing_conns >= self.MAX_CONNECTIONS_PER_USER:
                await websocket.close(code=1008, reason=f"Max {self.MAX_CONNECTIONS_PER_USER} connections per user")
                return False, f"Max connections exceeded"
            
            # Create connection wrapper
            wrapper = ConnectionWrapper(websocket, user_id, user_role)
            
            # Add to active connections
            if user_id not in self.active_connections:
                self.active_connections[user_id] = []
            self.active_connections[user_id].append(wrapper)
            self.user_roles[user_id] = user_role
            
            # Start message sender task
            await wrapper.start_sender()
            
            # Record connection
            self._record_connection(user_id)
            self.total_connections_handled += 1
            
        # Auto-join role-based rooms
        await self._auto_join_rooms(user_id, user_role)
        
        logger.info(
            f"🔌 WebSocket connected: user_id={user_id}, "
            f"role={user_role}, total_connections={self.get_connection_count()}, "
            f"user_connections={existing_conns + 1}"
        )
        
        # Send welcome message
        await self.send_to_user(
            user_id,
            {
                "type": "connection_established",
                "data": {
                    "message": "Connected to notification server",
                    "timestamp": _utc_now().isoformat(),
                    "user_id": user_id,
                    "role": user_role,
                    "connection_id": id(wrapper)
                }
            }
        )
        
        return True, None

    async def disconnect(self, websocket: WebSocket, user_id: int) -> None:
        """Remove a disconnected WebSocket connection."""
        async with self._connection_lock:
            if user_id not in self.active_connections:
                return
                
            # Find and remove the wrapper
            wrapper_to_remove = None
            for wrapper in self.active_connections[user_id]:
                if wrapper.websocket == websocket:
                    wrapper_to_remove = wrapper
                    break
                    
            if wrapper_to_remove:
                await wrapper_to_remove.stop()
                self.active_connections[user_id].remove(wrapper_to_remove)
                
                # Log metrics
                logger.debug(
                    f"Connection stats for user {user_id}: "
                    f"sent={wrapper_to_remove.messages_sent}, "
                    f"failed={wrapper_to_remove.messages_failed}"
                )
            
            # Clean up if no more connections for this user
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                self.user_roles.pop(user_id, None)
                
                # Remove user from all rooms
                async with self._room_lock:
                    rooms_to_clean = []
                    for room_name, users in self.rooms.items():
                        if user_id in users:
                            users.discard(user_id)
                            if not users:
                                rooms_to_clean.append(room_name)
                    
                    for room_name in rooms_to_clean:
                        del self.rooms[room_name]
        
        logger.info(
            f"🔌 WebSocket disconnected: user_id={user_id}, "
            f"remaining_connections={self.get_connection_count()}"
        )

    async def _auto_join_rooms(self, user_id: int, user_role: str) -> None:
        """Auto-join user to relevant rooms based on role."""
        # All users join global room
        await self.join_room("global", user_id)
        
        # Role-based rooms
        await self.join_room(f"role:{user_role}", user_id)
        
        # Teachers and admins join plagiarism alerts room
        if user_role in ["teacher", "admin"]:
            await self.join_room("plagiarism_alerts", user_id)
        
        # Students join submissions room
        if user_role == "student":
            await self.join_room("student_submissions", user_id)
        
        logger.debug(f"User {user_id} auto-joined rooms for role {user_role}")

    # ================= ROOM MANAGEMENT =================
    
    async def join_room(self, room_name: str, user_id: int) -> bool:
        """
        Add user to a room.
        
        Returns:
            True if successful, False otherwise
        """
        # Validate room name
        if not self._is_valid_room_name(room_name):
            logger.warning(f"Invalid room name attempted: {room_name}")
            return False
            
        async with self._room_lock:
            if room_name not in self.rooms:
                self.rooms[room_name] = set()
            
            self.rooms[room_name].add(user_id)
            logger.debug(f"User {user_id} joined room '{room_name}'")
            return True

    async def leave_room(self, room_name: str, user_id: int) -> bool:
        """
        Remove user from a room.
        
        Returns:
            True if successful, False otherwise
        """
        async with self._room_lock:
            if room_name in self.rooms:
                self.rooms[room_name].discard(user_id)
                
                # Clean up empty rooms
                if not self.rooms[room_name]:
                    del self.rooms[room_name]
                logger.debug(f"User {user_id} left room '{room_name}'")
                return True
        return False

    def _is_valid_room_name(self, room_name: str) -> bool:
        """Validate room name format."""
        if not room_name or not isinstance(room_name, str):
            return False
        # Only allow alphanumeric, hyphens, underscores, and colons
        import re
        return bool(re.match(r'^[a-zA-Z0-9_\-:]+$', room_name))

    async def get_room_users(self, room_name: str) -> List[int]:
        """Get all users in a room."""
        return list(self.rooms.get(room_name, set()))

    # ================= SENDING MESSAGES =================
    
    async def send_to_user(
        self,
        user_id: int,
        message: Dict[str, Any],
        exclude_wrapper: Optional[ConnectionWrapper] = None
    ) -> int:
        """
        Send a message to a specific user.
        
        Returns:
            Number of successful sends
        """
        if user_id not in self.active_connections:
            return 0
        
        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = _utc_now().isoformat()
        
        sent_count = 0
        failed_wrappers = []
        
        for wrapper in self.active_connections[user_id]:
            if wrapper == exclude_wrapper:
                continue
                
            if await wrapper.send(message):
                sent_count += 1
                self.total_messages_sent += 1
            else:
                failed_wrappers.append(wrapper)
        
        # Clean up failed connections
        for wrapper in failed_wrappers:
            await self.disconnect(wrapper.websocket, user_id)
            self.total_errors += 1
        
        return sent_count

    async def send_to_room(
        self,
        room_name: str,
        message: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> int:
        """
        Broadcast a message to all users in a room.
        
        Returns:
            Number of successful sends
        """
        if room_name not in self.rooms:
            return 0
        
        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = _utc_now().isoformat()
        
        # Add room info
        message["room"] = room_name
        
        # Send to all users in parallel
        tasks = []
        for user_id in self.rooms[room_name]:
            if user_id == exclude_user_id:
                continue
            tasks.append(self.send_to_user(user_id, message))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successful sends
        sent_count = 0
        for result in results:
            if isinstance(result, int):
                sent_count += result
            elif isinstance(result, Exception):
                self.total_errors += 1
                logger.error(f"Error sending to room {room_name}: {result}")
        
        return sent_count

    async def broadcast_to_role(
        self,
        role: str,
        message: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> int:
        """Broadcast a message to all users with a specific role."""
        return await self.send_to_room(f"role:{role}", message, exclude_user_id)

    async def broadcast_to_teachers(
        self,
        message: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> int:
        """Broadcast a message to all teachers."""
        return await self.broadcast_to_role("teacher", message, exclude_user_id)

    async def broadcast_to_admins(
        self,
        message: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> int:
        """Broadcast a message to all admins."""
        return await self.broadcast_to_role("admin", message, exclude_user_id)

    async def broadcast_to_all(
        self,
        message: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> int:
        """Broadcast a message to all connected users."""
        return await self.send_to_room("global", message, exclude_user_id)

    # ================= SPECIFIC NOTIFICATIONS =================
    
    async def notify_submission_status(
        self,
        user_id: int,
        submission_id: int,
        status: str,
        problem_title: str = None
    ) -> None:
        """Notify user about submission status change."""
        message = {
            "type": NotificationType.SUBMISSION_STATUS,
            "data": {
                "submission_id": submission_id,
                "status": status,
                "problem_title": problem_title,
                "updated_at": _utc_now().isoformat()
            }
        }
        await self.send_to_user(user_id, message)

    async def notify_submission_completed(
        self,
        user_id: int,
        submission_id: int,
        result: Dict[str, Any]
    ) -> None:
        """Notify user that submission has been judged."""
        message = {
            "type": NotificationType.SUBMISSION_COMPLETED,
            "data": {
                "submission_id": submission_id,
                "result": result,
                "completed_at": _utc_now().isoformat()
            }
        }
        await self.send_to_user(user_id, message)

    async def notify_judge_progress(
        self,
        user_id: int,
        submission_id: int,
        current_test: int,
        total_tests: int,
        message_text: str = None
    ) -> None:
        """Notify user about judging progress."""
        progress = (current_test / total_tests) * 100 if total_tests > 0 else 0
        
        notification = {
            "type": NotificationType.JUDGE_PROGRESS,
            "data": {
                "submission_id": submission_id,
                "current_test": current_test,
                "total_tests": total_tests,
                "progress": round(progress, 1),
                "message": message_text or f"Running test {current_test}/{total_tests}"
            }
        }
        await self.send_to_user(user_id, notification)

    async def notify_plagiarism_alert(
        self,
        teacher_ids: List[int],
        problem_id: int,
        problem_title: str,
        submission_id: int,
        similarity_score: float,
        student1_name: str,
        student2_name: str
    ) -> None:
        """Notify teachers about detected plagiarism."""
        risk_level = "high" if similarity_score >= 0.7 else "medium" if similarity_score >= 0.5 else "low"
        
        message = {
            "type": NotificationType.PLAGIARISM_ALERT,
            "data": {
                "problem_id": problem_id,
                "problem_title": problem_title,
                "submission_id": submission_id,
                "similarity_score": round(similarity_score * 100, 2),
                "similarity_percentage": round(similarity_score * 100, 2),
                "risk_level": risk_level,
                "students": [student1_name, student2_name],
                "detected_at": _utc_now().isoformat()
            }
        }
        
        # Send to each teacher
        tasks = [self.send_to_user(teacher_id, message) for teacher_id in teacher_ids]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def notify_leaderboard_update(
        self,
        problem_id: int = None,
        leaderboard_data: Dict[str, Any] = None
    ) -> None:
        """Notify about leaderboard updates."""
        message = {
            "type": NotificationType.LEADERBOARD_UPDATE,
            "data": {
                "problem_id": problem_id,
                "leaderboard": leaderboard_data,
                "updated_at": _utc_now().isoformat()
            }
        }
        
        if problem_id:
            await self.send_to_room(f"problem:{problem_id}", message)
        else:
            await self.broadcast_to_all(message)

    async def notify_problem_update(
        self,
        problem_id: int,
        problem_title: str,
        action: str
    ) -> None:
        """Notify about problem changes."""
        message = {
            "type": NotificationType.PROBLEM_UPDATE,
            "data": {
                "problem_id": problem_id,
                "problem_title": problem_title,
                "action": action,
                "updated_at": _utc_now().isoformat()
            }
        }
        await self.broadcast_to_all(message)

    async def send_system_announcement(
        self,
        title: str,
        message_text: str,
        priority: str = "info"
    ) -> None:
        """Send system announcement to all users."""
        message = {
            "type": NotificationType.SYSTEM_ANNOUNCEMENT,
            "data": {
                "title": title,
                "message": message_text,
                "priority": priority,
                "announced_at": _utc_now().isoformat()
            }
        }
        await self.broadcast_to_all(message)

    # ================= HEARTBEAT & HEALTH =================
    
    async def handle_ping(self, websocket: WebSocket, user_id: int) -> None:
        """Handle ping from client and respond with pong."""
        async with self._connection_lock:
            if user_id in self.active_connections:
                for wrapper in self.active_connections[user_id]:
                    if wrapper.websocket == websocket:
                        wrapper.last_heartbeat = _utc_now()
                        break
        
        await websocket.send_json({
            "type": "pong",
            "timestamp": _utc_now().isoformat()
        })
    
    async def _monitor_heartbeats(self):
        """Background task to monitor heartbeat timeouts."""
        while True:
            try:
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)
                now = _utc_now()
                timeout_connections = []
                
                async with self._connection_lock:
                    for user_id, wrappers in list(self.active_connections.items()):
                        for wrapper in wrappers:
                            if (now - wrapper.last_heartbeat).total_seconds() > self.HEARTBEAT_TIMEOUT:
                                timeout_connections.append((wrapper, user_id))
                
                # Disconnect timeout connections
                for wrapper, user_id in timeout_connections:
                    logger.warning(f"Heartbeat timeout for user {user_id}")
                    await self.disconnect(wrapper.websocket, user_id)
                    self.total_errors += 1
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat monitor: {e}")
                await asyncio.sleep(5)
    
    async def _cleanup_zombie_connections(self):
        """Background task to cleanup zombie connections."""
        while True:
            try:
                await asyncio.sleep(self.CLEANUP_INTERVAL)
                zombie_connections = []
                
                async with self._connection_lock:
                    for user_id, wrappers in list(self.active_connections.items()):
                        for wrapper in wrappers:
                            if not wrapper.is_alive():
                                zombie_connections.append((wrapper, user_id))
                
                # Cleanup zombie connections
                for wrapper, user_id in zombie_connections:
                    logger.info(f"Cleaning up zombie connection for user {user_id}")
                    await self.disconnect(wrapper.websocket, user_id)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in zombie cleanup: {e}")
                await asyncio.sleep(5)

    # ================= UTILITY METHODS =================
    
    def is_user_connected(self, user_id: int) -> bool:
        """Check if user has any active connections."""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return sum(len(conns) for conns in self.active_connections.values())

    def get_unique_users_count(self) -> int:
        """Get number of unique users connected."""
        return len(self.active_connections)

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        stats = {
            "total_connections": self.get_connection_count(),
            "unique_users": self.get_unique_users_count(),
            "rooms": len(self.rooms),
            "total_connections_handled": self.total_connections_handled,
            "total_messages_sent": self.total_messages_sent,
            "total_errors": self.total_errors,
            "by_role": {},
            "by_room": {},
            "user_connections": {}
        }
        
        # Count by role
        for user_id, role in self.user_roles.items():
            stats["by_role"][role] = stats["by_role"].get(role, 0) + 1
        
        # Count by room
        for room_name, users in self.rooms.items():
            stats["by_room"][room_name] = len(users)
        
        # Count connections per user
        for user_id, wrappers in self.active_connections.items():
            stats["user_connections"][user_id] = len(wrappers)
        
        return stats


# ================= WEBSOCKET ENDPOINT DEPENDENCY =================

class WebSocketManager:
    """Wrapper for WebSocket endpoint with authentication."""
    
    def __init__(self):
        self.manager = ConnectionManager()
        self._initialized = False
    
    async def initialize(self):
        """Initialize background tasks."""
        if not self._initialized:
            await self.manager.start_background_tasks()
            self._initialized = True
    
    async def handle_connection(
        self,
        websocket: WebSocket,
        user_id: int,
        user_role: str = "student"
    ):
        """Handle WebSocket connection lifecycle."""
        await self.initialize()
        
        # Accept connection
        success, error = await self.manager.connect(websocket, user_id, user_role)
        if not success:
            return
        
        try:
            while True:
                # Set receive timeout
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                except asyncio.TimeoutError:
                    # Send heartbeat ping
                    await self.manager.handle_ping(websocket, user_id)
                    continue
                
                try:
                    message = json.loads(data)
                    await self._handle_message(websocket, user_id, message)
                except json.JSONDecodeError:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": "Invalid JSON format"}
                    })
                    
        except WebSocketDisconnect:
            await self.manager.disconnect(websocket, user_id)
        except Exception as e:
            logger.error(f"Unexpected error in WebSocket handler: {e}")
            await self.manager.disconnect(websocket, user_id)
    
    async def _handle_message(
        self,
        websocket: WebSocket,
        user_id: int,
        message: Dict[str, Any]
    ) -> None:
        """Handle incoming WebSocket messages."""
        msg_type = message.get("type")
        
        if msg_type in ["ping", "heartbeat"]:
            await self.manager.handle_ping(websocket, user_id)
        
        elif msg_type == "subscribe":
            room_name = message.get("room")
            if room_name:
                if await self.manager.join_room(room_name, user_id):
                    await websocket.send_json({
                        "type": "subscribed",
                        "data": {"room": room_name}
                    })
                else:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": "Invalid room name"}
                    })
        
        elif msg_type == "unsubscribe":
            room_name = message.get("room")
            if room_name:
                await self.manager.leave_room(room_name, user_id)
                await websocket.send_json({
                    "type": "unsubscribed",
                    "data": {"room": room_name}
                })
        
        elif msg_type == "get_stats":
            if self.manager.user_roles.get(user_id) in ["teacher", "admin"]:
                await websocket.send_json({
                    "type": "stats",
                    "data": self.manager.get_connection_stats()
                })
        
        else:
            await websocket.send_json({
                "type": "error",
                "data": {"message": f"Unknown message type: {msg_type}"}
            })
    
    # Delegate methods for convenience
    async def send_to_user(self, user_id: int, message: Dict[str, Any]) -> int:
        """Send message to a specific user."""
        return await self.manager.send_to_user(user_id, message)
    
    async def broadcast_to_teachers(self, message: Dict[str, Any]) -> int:
        """Broadcast message to all teachers."""
        return await self.manager.broadcast_to_teachers(message)
    
    async def broadcast_to_admins(self, message: Dict[str, Any]) -> int:
        """Broadcast message to all admins."""
        return await self.manager.broadcast_to_admins(message)
    
    async def broadcast_to_all(self, message: Dict[str, Any]) -> int:
        """Broadcast message to all connected users."""
        return await self.manager.broadcast_to_all(message)
    
    async def notify_submission_status(
        self, user_id: int, submission_id: int, status: str, problem_title: str = None
    ) -> None:
        """Notify user about submission status."""
        await self.manager.notify_submission_status(user_id, submission_id, status, problem_title)
    
    async def notify_submission_completed(
        self, user_id: int, submission_id: int, result: Dict[str, Any]
    ) -> None:
        """Notify user about submission completion."""
        await self.manager.notify_submission_completed(user_id, submission_id, result)
    
    async def notify_judge_progress(
        self, user_id: int, submission_id: int, current_test: int, total_tests: int, message_text: str = None
    ) -> None:
        """Notify user about judge progress."""
        await self.manager.notify_judge_progress(user_id, submission_id, current_test, total_tests, message_text)
    
    async def notify_plagiarism_alert(
        self, teacher_ids: List[int], problem_id: int, problem_title: str,
        submission_id: int, similarity_score: float, student1_name: str, student2_name: str
    ) -> None:
        """Notify teachers about plagiarism."""
        await self.manager.notify_plagiarism_alert(
            teacher_ids, problem_id, problem_title, submission_id,
            similarity_score, student1_name, student2_name
        )
    
    async def notify_leaderboard_update(self, problem_id: int = None, leaderboard_data: Dict[str, Any] = None) -> None:
        """Notify about leaderboard update."""
        await self.manager.notify_leaderboard_update(problem_id, leaderboard_data)
    
    async def notify_problem_update(self, problem_id: int, problem_title: str, action: str) -> None:
        """Notify about problem update."""
        await self.manager.notify_problem_update(problem_id, problem_title, action)
    
    async def send_system_announcement(self, title: str, message_text: str, priority: str = "info") -> None:
        """Send system announcement."""
        await self.manager.send_system_announcement(title, message_text, priority)
    
    async def shutdown(self):
        """Graceful shutdown of WebSocket manager."""
        await self.manager.stop_background_tasks()
        logger.info("WebSocket manager shut down gracefully")


# ================= GLOBAL INSTANCE =================
ws_manager = WebSocketManager()


# ================= INITIALIZATION =================
async def init_websocket_manager():
    """Initialize WebSocket manager (call from lifespan)."""
    await ws_manager.initialize()
    return ws_manager


async def shutdown_websocket_manager():
    """Shutdown WebSocket manager (call from lifespan)."""
    await ws_manager.shutdown()


# ================= STARTUP MESSAGE =================
print("=" * 60)
print("✅ WEBSOCKET MANAGER V2.0 LOADED SUCCESSFULLY")
print("=" * 60)
print(f"📊 Configuration:")
print(f"   - Max connections per user: {ConnectionManager.MAX_CONNECTIONS_PER_USER}")
print(f"   - Rate limit: {ConnectionManager.MAX_CONNECTIONS_PER_MINUTE}/minute")
print(f"   - Heartbeat timeout: {ConnectionManager.HEARTBEAT_TIMEOUT}s")
print(f"   - Heartbeat interval: {ConnectionManager.HEARTBEAT_INTERVAL}s")
print(f"   - Cleanup interval: {ConnectionManager.CLEANUP_INTERVAL}s")
print("=" * 60)
print(f"📡 WebSocket Features:")
print(f"   - Real-time submission status")
print(f"   - Live judge progress")
print(f"   - Plagiarism alerts")
print(f"   - Leaderboard updates")
print(f"   - System announcements")
print("=" * 60)