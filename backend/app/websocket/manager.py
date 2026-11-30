import uuid
import json
from fastapi import WebSocket


class ConnectionManager:
    """Tracks live WebSocket connections keyed by hospital_id so an event
    for Hospital A is never broadcast to a Hospital B connection. This is
    an in-process manager (fine for a single backend instance); a
    multi-instance deployment would back this with Redis pub/sub instead.
    """

    def __init__(self):
        self._connections: dict[uuid.UUID, set[WebSocket]] = {}

    async def connect(self, hospital_id: uuid.UUID, ws: WebSocket):
        await ws.accept()
        self._connections.setdefault(hospital_id, set()).add(ws)

    def disconnect(self, hospital_id: uuid.UUID, ws: WebSocket):
        conns = self._connections.get(hospital_id)
        if conns and ws in conns:
            conns.remove(ws)
            if not conns:
                self._connections.pop(hospital_id, None)

    async def broadcast(self, hospital_id: uuid.UUID, event_type: str, payload: dict):
        conns = self._connections.get(hospital_id)
        if not conns:
            return
        message = json.dumps({"event_type": event_type, "payload": payload})
        dead = []
        for conn in conns:
            try:
                await conn.send_text(message)
            except Exception:
                dead.append(conn)
        for d in dead:
            self.disconnect(hospital_id, d)


manager = ConnectionManager()
