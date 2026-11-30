import uuid
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Hospital, User, Patient, Bed, Doctor, Resource
from app.api.deps import get_auth_context, AuthContext, require_roles
from app.ai.safety_engine import mask_patient_for_role
from app.schemas.patients import PatientOut

router = APIRouter(prefix="/api", tags=["hospitals"])


class HospitalOut(BaseModel):
    id: uuid.UUID
    public_hospital_code: str
    name: str
    hospital_type: str
    registration_number: str
    city: str
    timezone: str
    total_beds: int
    icu_beds: int
    emergency_beds: int
    status: str

    class Config:
        from_attributes = True


class HospitalPatch(BaseModel):
    name: str | None = None
    address: str | None = None
    city: str | None = None
    timezone: str | None = None
    total_beds: int | None = None
    icu_beds: int | None = None
    emergency_beds: int | None = None


@router.get("/hospitals/current", response_model=HospitalOut)
def current_hospital(ctx: AuthContext = Depends(get_auth_context)):
    return ctx.hospital


@router.patch("/hospitals/current", response_model=HospitalOut)
def update_current_hospital(
    payload: HospitalPatch, db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN")),
):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ctx.hospital, field, value)
    db.commit()
    db.refresh(ctx.hospital)
    return ctx.hospital


class ProfileOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str
    job_title: str
    department: str
    role: str
    hospital_id: uuid.UUID
    hospital_name: str
    hospital_code: str
    status: str


class ProfilePatch(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    job_title: str | None = None
    department: str | None = None


@router.get("/profile", response_model=ProfileOut)
def get_profile(ctx: AuthContext = Depends(get_auth_context)):
    return ProfileOut(
        id=ctx.user.id, email=ctx.user.email, full_name=ctx.user.full_name,
        phone=ctx.user.phone, job_title=ctx.user.job_title, department=ctx.user.department,
        role=ctx.role, hospital_id=ctx.hospital.id, hospital_name=ctx.hospital.name,
        hospital_code=ctx.hospital.public_hospital_code, status=ctx.user.status,
    )


@router.patch("/profile", response_model=ProfileOut)
def update_profile(payload: ProfilePatch, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ctx.user, field, value)
    db.commit()
    db.refresh(ctx.user)
    return get_profile(ctx)


@router.get("/profile/hospital")
def profile_hospital(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    h = ctx.hospital
    occupied_beds = db.query(Bed).filter(Bed.hospital_id == h.id, Bed.status == "OCCUPIED").count()
    reserved_beds = db.query(Bed).filter(Bed.hospital_id == h.id, Bed.status == "RESERVED").count()
    total_beds_actual = db.query(Bed).filter(Bed.hospital_id == h.id).count()
    icu_beds_total = db.query(Bed).filter(Bed.hospital_id == h.id, Bed.department == "ICU").count()
    icu_beds_used = db.query(Bed).filter(Bed.hospital_id == h.id, Bed.department == "ICU", Bed.status.in_(["OCCUPIED", "RESERVED"])).count()
    doctors_total = db.query(Doctor).filter(Doctor.hospital_id == h.id).count()
    doctors_available = db.query(Doctor).filter(Doctor.hospital_id == h.id, Doctor.availability == "AVAILABLE").count()
    active_patients = db.query(Patient).filter(Patient.hospital_id == h.id, Patient.status.in_(["WAITING", "TRIAGED", "ADMITTED"])).count()
    critical_patients = db.query(Patient).filter(Patient.hospital_id == h.id, Patient.priority == "P1", Patient.status != "DISCHARGED").count()
    resource_alerts = db.query(Resource).filter(Resource.hospital_id == h.id, Resource.status.in_(["WARNING", "CRITICAL"])).count()

    return {
        "hospital": HospitalOut.model_validate(h),
        "operational_summary": {
            "active_patients": active_patients,
            "critical_patients": critical_patients,
            "occupied_beds": occupied_beds + reserved_beds,
            "available_beds": max(total_beds_actual - occupied_beds - reserved_beds, 0),
            "total_beds": total_beds_actual,
            "icu_utilization_pct": round((icu_beds_used / icu_beds_total) * 100, 1) if icu_beds_total else 0.0,
            "available_doctors": doctors_available,
            "total_doctors": doctors_total,
            "resource_alerts": resource_alerts,
        },
    }


@router.get("/profile/patients", response_model=list[PatientOut])
def profile_patients(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    patients = (
        db.query(Patient)
        .filter(Patient.hospital_id == ctx.hospital_id)
        .order_by(Patient.created_at.desc())
        .all()
    )
    out = [PatientOut.model_validate(p).model_dump() for p in patients]
    masked = [mask_patient_for_role(p, db, ctx.role) for p in out]
    db.commit()
    return masked
