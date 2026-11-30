import uuid
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Doctor
from app.api.deps import get_auth_context, AuthContext, require_roles

router = APIRouter(prefix="/api/doctors", tags=["doctors"])


class DoctorOut(BaseModel):
    id: uuid.UUID
    public_doctor_code: str
    display_name: str
    specialty: str
    availability: str
    workload: int
    max_workload: int

    class Config:
        from_attributes = True


class DoctorCreate(BaseModel):
    display_name: str
    specialty: str
    max_workload: int = 6
    shift_start: str = "08:00"
    shift_end: str = "20:00"


@router.get("", response_model=list[DoctorOut])
def list_doctors(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    return db.query(Doctor).filter(Doctor.hospital_id == ctx.hospital_id).all()


@router.post("", response_model=DoctorOut, status_code=201)
def create_doctor(
    payload: DoctorCreate,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "OPERATIONS_MANAGER")),
):
    count = db.query(Doctor).filter(Doctor.hospital_id == ctx.hospital_id).count()
    doctor = Doctor(
        hospital_id=ctx.hospital_id,
        public_doctor_code=f"DOC-{count + 1:03d}",
        **payload.model_dump(),
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor
