# backend/app/api/v1/websocket.py

"""
WebSocket routes for real-time notifications.
"""

from fastapi import WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
import logging

from app.core.websocket_manager import ws_manager
from app.core.auth import get_current_user_ws
from app.models.user import User

logger = logging.getLogger(__name__)

from fastapi import APIRouter
router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time notifications.
    
    Connect to: ws://localhost:8000/ws?token=<jwt_token>
    
    Message types:
    - ping: Keep connection alive
    - subscribe: Join a room ({"type": "subscribe", "room": "room_name"})
    - unsubscribe: Leave a room ({"type": "unsubscribe", "room": "room_name"})
    - get_stats: Get connection stats (teacher/admin only)
    """
    # Authenticate user
    user = await get_current_user_ws(token)
    
    if not user:
        logger.warning("WebSocket connection rejected: Invalid authentication")
        await websocket.close(code=1008, reason="Invalid authentication")
        return
    
    # Get role as string (handle both string and enum)
    if hasattr(user.role, 'value'):
        role_value = user.role.value.lower()
    else:
        role_value = str(user.role).lower()
    
    logger.info(f"WebSocket connected: user={user.username} (ID: {user.id}), role={role_value}")
    
    # Handle connection
    await ws_manager.handle_connection(
        websocket=websocket,
        user_id=user.id,
        user_role=role_value  # Pass string instead of enum
    )