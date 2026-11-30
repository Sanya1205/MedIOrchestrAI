import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import User, HospitalMembership, MembershipStatus, Hospital
from app.security.auth import decode_access_token
from app.websocket.manager import manager

router = APIRouter(tags=["websocket"])


def _authorize_ws(token: str, db: Session) -> uuid.UUID | None:
    """Mirrors get_auth_context's tenant checks, adapted for the WS
    handshake where a Bearer header isn't available - the access token is
    passed as a query parameter instead (wss:// only in production).
    """
    try:
        payload = decode_access_token(token)
    except ValueError:
        return None

    hospital_id = payload.get("hospital_id")
    if not hospital_id:
        return None

    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or user.status != "ACTIVE":
        return None

    membership = (
        db.query(HospitalMembership)
        .filter(
            HospitalMembership.user_id == user.id,
            HospitalMembership.hospital_id == uuid.UUID(hospital_id),
            HospitalMembership.membership_status == MembershipStatus.ACTIVE,
        )
        .first()
    )
    if membership is None:
        return None

    hospital = db.get(Hospital, uuid.UUID(hospital_id))
    if hospital is None or hospital.status != "ACTIVE":
        return None

    return hospital.id


@router.websocket("/ws/events")
async def hospital_events(websocket: WebSocket, token: str = Query(...)):
    db = SessionLocal()
    try:
        hospital_id = _authorize_ws(token, db)
    finally:
        db.close()

    if hospital_id is None:
        await websocket.close(code=4401)
        return

    await manager.connect(hospital_id, websocket)
    try:
        while True:
            # Clients don't need to send anything; we just keep the socket
            # open and use recv as a disconnect detector.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(hospital_id, websocket)
