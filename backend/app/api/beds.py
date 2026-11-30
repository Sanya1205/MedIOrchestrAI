import uuid
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Bed
from app.api.deps import get_auth_context, AuthContext, require_roles

router = APIRouter(prefix="/api/beds", tags=["beds"])


class BedOut(BaseModel):
    id: uuid.UUID
    public_bed_code: str
    department: str
    bed_type: str
    status: str
    reserved_patient_id: uuid.UUID | None

    class Config:
        from_attributes = True


class BedCreate(BaseModel):
    department: str
    bed_type: str = "STANDARD"


class BedPatch(BaseModel):
    status: str


@router.get("", response_model=list[BedOut])
def list_beds(department: str | None = None, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    query = db.query(Bed).filter(Bed.hospital_id == ctx.hospital_id)
    if department:
        query = query.filter(Bed.department == department)
    return query.all()


@router.post("", response_model=BedOut, status_code=201)
def create_bed(
    payload: BedCreate,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "OPERATIONS_MANAGER")),
):
    count = db.query(Bed).filter(Bed.hospital_id == ctx.hospital_id).count()
    bed = Bed(hospital_id=ctx.hospital_id, public_bed_code=f"BED-{count + 1:04d}", **payload.model_dump())
    db.add(bed)
    db.commit()
    db.refresh(bed)
    return bed


@router.patch("/{bed_id}", response_model=BedOut)
def patch_bed(
    bed_id: uuid.UUID, payload: BedPatch,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "OPERATIONS_MANAGER")),
):
    bed = db.get(Bed, bed_id)
    if bed is None or bed.hospital_id != ctx.hospital_id:
        raise HTTPException(status_code=404, detail="Bed not found")
    bed.status = payload.status
    if payload.status == "AVAILABLE":
        bed.reserved_patient_id = None
    db.commit()
    db.refresh(bed)
    return bed
