import json
import logging
from collections import defaultdict

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self._connections[session_id].append(websocket)
        logger.info("ws_connect", extra={"session_id": session_id})

    def disconnect(self, websocket: WebSocket, session_id: str):
        connections = self._connections.get(session_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self._connections.pop(session_id, None)
        logger.info("ws_disconnect", extra={"session_id": session_id})

    async def broadcast_to_session(self, session_id: str, event_type: str, payload: dict):
        event = json.dumps({"type": event_type, "session_id": session_id, "payload": payload})
        dead: list[WebSocket] = []
        for ws in self._connections.get(session_id, []):
            try:
                await ws.send_text(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, session_id)


manager = ConnectionManager()
