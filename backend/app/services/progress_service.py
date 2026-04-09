import asyncio
import json
import logging
from typing import Dict, List
from fastapi import WebSocket
from app.models.domain.audit import ProgressEvent

logger = logging.getLogger(__name__)


class ProgressService:
    def __init__(self):
        self._connections: Dict[str, List[WebSocket]] = {}
        self._latest_events: Dict[str, ProgressEvent] = {}

    async def connect(self, audit_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections.setdefault(audit_id, []).append(websocket)
        if audit_id in self._latest_events:
            try:
                await websocket.send_json(self._latest_events[audit_id].model_dump(mode="json"))
            except Exception:
                pass

    def disconnect(self, audit_id: str, websocket: WebSocket):
        conns = self._connections.get(audit_id, [])
        if websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, event: ProgressEvent):
        self._latest_events[event.audit_id] = event
        dead = []
        for ws in self._connections.get(event.audit_id, []):
            try:
                await ws.send_json(event.model_dump(mode="json"))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(event.audit_id, ws)


progress_service = ProgressService()
