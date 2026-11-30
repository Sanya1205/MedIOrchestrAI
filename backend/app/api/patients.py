import random
import string
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Patient
from app.schemas.patients import PatientCreateRequest, PatientOut, PatientAssessmentOut, AgentDecisionOut
from app.api.deps import get_auth_context, AuthContext
from app.services.orchestration_service import run_full_assessment
from app.ai.safety_engine import mask_patient_for_role
from app.websocket.manager import manager

router = APIRouter(prefix="/api/patients", tags=["patients"])


def _new_patient_code() -> str:
    return "PX-" + "".join(random.choices(string.digits, k=4))


@router.get("", response_model=list[PatientOut])
def list_patients(status_filter: str | None = None, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    query = db.query(Patient).filter(Patient.hospital_id == ctx.hospital_id)
    if status_filter:
        query = query.filter(Patient.status == status_filter)
    patients = query.order_by(Patient.created_at.desc()).all()
    out = [PatientOut.model_validate(p).model_dump() for p in patients]
    masked = [mask_patient_for_role(p, db, ctx.role) for p in out]
    db.commit()  # persist any SR-021 trigger_count bumps
    return masked


@router.post("", response_model=PatientOut, status_code=201)
def create_patient(
    payload: PatientCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(get_auth_context),
):
    patient = Patient(
        hospital_id=ctx.hospital_id,
        public_patient_code=_new_patient_code(),
        **payload.model_dump(),
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    background_tasks.add_task(
        manager.broadcast, ctx.hospital_id, "PATIENT_CREATED",
        {"patient_id": str(patient.id), "public_patient_code": patient.public_patient_code, "department": patient.department},
    )
    return patient


def _get_owned_patient(db: Session, ctx: AuthContext, patient_id: uuid.UUID) -> Patient:
    patient = db.get(Patient, patient_id)
    # Tenant isolation: a patient belonging to a different hospital returns
    # 404, exactly as if it did not exist - it never leaks a 403 that would
    # confirm the ID belongs to someone else's data.
    if patient is None or patient.hospital_id != ctx.hospital_id:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: uuid.UUID, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    return _get_owned_patient(db, ctx, patient_id)


@router.post("/{patient_id}/assess", response_model=PatientAssessmentOut)
def assess_patient(
    patient_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(get_auth_context),
):
    patient = _get_owned_patient(db, ctx, patient_id)
    result = run_full_assessment(db, ctx.hospital_id, patient, ctx.user.id)

    for decision in result["decisions"]:
        background_tasks.add_task(
            manager.broadcast, ctx.hospital_id, f"{decision.agent_type}_DECISION",
            {
                "patient_id": str(patient.id),
                "public_patient_code": patient.public_patient_code,
                "agent_type": decision.agent_type,
                "status": decision.status,
                "reasons": decision.reasons,
                "confidence": decision.confidence,
            },
        )
    for conflict in result["conflicts"]:
        background_tasks.add_task(manager.broadcast, ctx.hospital_id, "CONFLICT_DETECTED", conflict)
    for event in result["safety_events"]:
        background_tasks.add_task(manager.broadcast, ctx.hospital_id, "SAFETY_EVENT", event)
    background_tasks.add_task(
        manager.broadcast, ctx.hospital_id, "FINAL_DECISION",
        {
            "patient_id": str(patient.id),
            "public_patient_code": patient.public_patient_code,
            "priority": patient.priority,
            "status": patient.status,
        },
    )

    return PatientAssessmentOut(
        patient=PatientOut.model_validate(result["patient"]),
        decisions=[AgentDecisionOut.model_validate(d) for d in result["decisions"]],
        conflicts=result["conflicts"],
        safety_events=result["safety_events"],
    )
