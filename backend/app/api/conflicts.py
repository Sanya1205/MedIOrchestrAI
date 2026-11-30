import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Conflict
from app.api.deps import get_auth_context, AuthContext

router = APIRouter(prefix="/api/conflicts", tags=["conflicts"])


class ConflictOut(BaseModel):
    id: uuid.UUID
    conflict_type: str
    competing_requests: list
    resolution: dict | None
    status: str

    class Config:
        from_attributes = True


@router.get("", response_model=list[ConflictOut])
def list_conflicts(status_filter: str | None = None, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    query = db.query(Conflict).filter(Conflict.hospital_id == ctx.hospital_id)
    if status_filter:
        query = query.filter(Conflict.status == status_filter)
    return query.order_by(Conflict.created_at.desc()).all()


@router.get("/{conflict_id}", response_model=ConflictOut)
def get_conflict(conflict_id: uuid.UUID, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    conflict = db.get(Conflict, conflict_id)
    if conflict is None or conflict.hospital_id != ctx.hospital_id:
        raise HTTPException(status_code=404, detail="Conflict not found")
    return conflict
