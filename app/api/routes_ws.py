"""
miniLIS — WebSocket endpoint for real-time notifications.

Clients connect with their JWT token as a query parameter.
The server broadcasts new notifications when they are created.
"""
import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import jwt, JWTError

from app.core.config import settings

router = APIRouter()

# ── Connection Manager ────────────────────────────────────────

class ConnectionManager:
    """Manages active WebSocket connections, keyed by user role."""

    def __init__(self):
        self._connections: Dict[str, Set[WebSocket]] = {}  # role -> set of websockets
        self._user_connections: Dict[int, Set[WebSocket]] = {}  # user_id -> set

    async def connect(self, websocket: WebSocket, user_id: int, role: str):
        await websocket.accept()
        self._connections.setdefault(role, set()).add(websocket)
        self._user_connections.setdefault(user_id, set()).add(websocket)

    def disconnect(self, websocket: WebSocket, user_id: int, role: str):
        if role in self._connections:
            self._connections[role].discard(websocket)
        if user_id in self._user_connections:
            self._user_connections[user_id].discard(websocket)

    async def broadcast_to_role(self, role: str, message: dict):
        """Send a message to all connected users with a given role."""
        conns = self._connections.get(role, set()).copy()
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def broadcast_to_user(self, user_id: int, message: dict):
        conns = self._user_connections.get(user_id, set()).copy()
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def broadcast_all(self, message: dict):
        """Broadcast to all connected clients."""
        all_conns = set()
        for conns in self._connections.values():
            all_conns.update(conns)
        for ws in all_conns:
            try:
                await ws.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()


def _verify_ws_token(token: str) -> dict:
    """Verify JWT token and return payload."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


@router.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket, token: str = Query(...)):
    """WebSocket endpoint. Connect with ?token=<jwt> query parameter."""
    payload = _verify_ws_token(token)
    if not payload:
        await websocket.close(code=4001, reason="Invalid token")
        return

    username = payload.get("sub", "unknown")
    role = payload.get("role", "RECEPCION")
    # We don't have user_id in the token, use hash of username
    user_id = hash(username) % 10000

    await manager.connect(websocket, user_id, role)
    try:
        while True:
            # Keep connection alive; clients can send pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id, role)


async def notify_role(role: str, notification_type: str, message: str, sample_id: int = None):
    """Helper to push a notification to all clients of a given role."""
    await manager.broadcast_to_role(role, {
        "type": "notification",
        "notification_type": notification_type,
        "message": message,
        "sample_id": sample_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


async def notify_all(notification_type: str, message: str, sample_id: int = None):
    """Push to all connected clients."""
    await manager.broadcast_all({
        "type": "notification",
        "notification_type": notification_type,
        "message": message,
        "sample_id": sample_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
