import uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import AgentDecision, Patient, Bed, Doctor, Resource, Conflict, SafetyEvent
from app.schemas.patients import AgentDecisionOut
from app.api.deps import get_auth_context, AuthContext, require_roles
from app.services.orchestration_service import run_full_assessment
from app.websocket.manager import manager

router = APIRouter(prefix="/api/agents", tags=["agents"])

AGENT_TYPES = ["TRIAGE", "BED", "DOCTOR", "RESOURCE", "COORDINATOR"]


@router.get("/status")
def agent_status(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    statuses = []
    for agent_type in AGENT_TYPES:
        last = (
            db.query(AgentDecision)
            .filter(AgentDecision.hospital_id == ctx.hospital_id, AgentDecision.agent_type == agent_type)
            .order_by(AgentDecision.created_at.desc())
            .first()
        )
        count_today = (
            db.query(AgentDecision)
            .filter(AgentDecision.hospital_id == ctx.hospital_id, AgentDecision.agent_type == agent_type)
            .count()
        )
        statuses.append({
            "agent_type": agent_type,
            "online": True,
            "decisions_total": count_today,
            "last_decision_at": last.created_at.isoformat() if last else None,
            "last_confidence": last.confidence if last else None,
        })
    return {"agents_active": len(AGENT_TYPES), "agents_total": len(AGENT_TYPES), "agents": statuses}


@router.get("/activity", response_model=list[AgentDecisionOut])
def agent_activity(limit: int = 20, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    return (
        db.query(AgentDecision)
        .filter(AgentDecision.hospital_id == ctx.hospital_id)
        .order_by(AgentDecision.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/decisions/{decision_id}", response_model=AgentDecisionOut)
def get_decision(decision_id: uuid.UUID, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    decision = db.get(AgentDecision, decision_id)
    if decision is None or decision.hospital_id != ctx.hospital_id:
        raise HTTPException(status_code=404, detail="Decision not found")
    return decision


@router.post("/optimize")
def optimize_resources(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "OPERATIONS_MANAGER")),
):
    """Re-runs the full 5-agent pipeline for every patient in this hospital
    that hasn't been admitted or discharged yet. This is a real
    re-optimization pass (not a cosmetic action) - it can move a patient
    into a bed that just freed up, re-route around a doctor who went
    off-shift, etc. Every resulting decision, conflict, and safety event is
    persisted exactly like a single-patient assessment.
    """
    pending = (
        db.query(Patient)
        .filter(Patient.hospital_id == ctx.hospital_id, Patient.status.in_(["WAITING", "TRIAGED"]))
        .all()
    )

    reassessed = 0
    newly_admitted = 0
    for patient in pending:
        result = run_full_assessment(db, ctx.hospital_id, patient, ctx.user.id)
        reassessed += 1
        if result["patient"].status == "ADMITTED":
            newly_admitted += 1
        background_tasks.add_task(
            manager.broadcast, ctx.hospital_id, "FINAL_DECISION",
            {
                "patient_id": str(patient.id),
                "public_patient_code": patient.public_patient_code,
                "priority": patient.priority,
                "status": patient.status,
            },
        )

    return {
        "patients_reassessed": reassessed,
        "newly_admitted": newly_admitted,
        "still_waiting": reassessed - newly_admitted,
    }


@router.get("/message-bus")
def message_bus(limit: int = 20, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    """Every agent decision reframed as a message the specialist agent sent
    to the Coordinator (or, for COORDINATOR decisions, the final ruling it
    broadcast back). This is a view over real AgentDecision rows - nothing
    here is synthesized or randomized.
    """
    decisions = (
        db.query(AgentDecision)
        .filter(AgentDecision.hospital_id == ctx.hospital_id)
        .order_by(AgentDecision.created_at.desc())
        .limit(limit)
        .all()
    )
    patient_ids = {d.patient_id for d in decisions}
    patients = {
        p.id: p
        for p in db.query(Patient).filter(Patient.id.in_(patient_ids)).all()
    } if patient_ids else {}

    SENDER_LABEL = {
        "TRIAGE": "TRIAGE_AGENT",
        "BED": "BED_ALLOCATION",
        "DOCTOR": "DOCTOR_SCHEDULING",
        "RESOURCE": "RESOURCE_AGENT",
        "COORDINATOR": "COORDINATOR",
    }

    messages = []
    for d in decisions:
        patient = patients.get(d.patient_id)
        is_coordinator = d.agent_type == "COORDINATOR"
        payload = (d.reasons or ["No reasons recorded"])[0]
        messages.append({
            "id": str(d.id),
            "created_at": d.created_at.isoformat(),
            "sender": SENDER_LABEL.get(d.agent_type, d.agent_type),
            "receiver": "ALL_AGENTS" if is_coordinator else "COORDINATOR",
            "payload": payload,
            "patient_code": patient.public_patient_code if patient else None,
            "priority": patient.priority if patient else None,
            "status": d.status,
            "confidence": d.confidence,
        })
    return {"messages": messages}


@router.get("/network-status")
def network_status(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    """Real, DB-derived status captions and load percentages for the
    Multi-Agent Center's four specialist nodes plus the Coordinator's
    trust/resolution stats - the same figures shown on Safety & Trust and
    the Conflicts list, just reused here for the node visualization.
    """
    hid = ctx.hospital_id
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)

    # TRIAGE
    triage_last_hour = (
        db.query(AgentDecision)
        .filter(AgentDecision.hospital_id == hid, AgentDecision.agent_type == "TRIAGE", AgentDecision.created_at >= one_hour_ago)
        .count()
    )
    triage_total = db.query(AgentDecision).filter(AgentDecision.hospital_id == hid, AgentDecision.agent_type == "TRIAGE").count()

    # BED
    total_beds = db.query(Bed).filter(Bed.hospital_id == hid).count()
    occupied_beds = db.query(Bed).filter(Bed.hospital_id == hid, Bed.status.in_(["OCCUPIED", "RESERVED"])).count()
    bed_load_pct = round((occupied_beds / total_beds) * 100, 1) if total_beds else 0.0

    # DOCTOR
    total_doctors = db.query(Doctor).filter(Doctor.hospital_id == hid).count()
    available_doctors = db.query(Doctor).filter(Doctor.hospital_id == hid, Doctor.availability == "AVAILABLE").count()
    doctor_load_pct = round(((total_doctors - available_doctors) / total_doctors) * 100, 1) if total_doctors else 0.0

    # RESOURCE
    resources = db.query(Resource).filter(Resource.hospital_id == hid).all()
    if resources:
        resource_load_pct = round(
            sum((1 - (r.available_quantity / r.total_quantity)) for r in resources if r.total_quantity) / len(resources) * 100, 1
        )
        low_stock = [r for r in resources if r.status in ("WARNING", "CRITICAL")]
    else:
        resource_load_pct = 0.0
        low_stock = []

    # COORDINATOR
    total_decisions = db.query(AgentDecision).filter(AgentDecision.hospital_id == hid).count()
    interventions = (
        db.query(SafetyEvent)
        .filter(SafetyEvent.hospital_id == hid, SafetyEvent.event_type.in_(["BLOCKED", "OVERRIDDEN"]))
        .count()
    )
    trust_score = 100.0 if total_decisions == 0 else max(0.0, round(100 - (interventions / total_decisions * 100 * 0.6), 1))

    total_conflicts = db.query(Conflict).filter(Conflict.hospital_id == hid).count()
    resolved_conflicts = db.query(Conflict).filter(Conflict.hospital_id == hid, Conflict.status == "RESOLVED").count()
    resolved_pct = round((resolved_conflicts / total_conflicts) * 100, 1) if total_conflicts else 100.0

    return {
        "coordinator": {"trust_score": trust_score, "resolved_pct": resolved_pct},
        "agents": [
            {
                "agent_type": "TRIAGE",
                "load_pct": min(100.0, triage_last_hour * 10.0),
                "caption": (
                    f"Analyzed {triage_last_hour} new admission(s) in the last hour"
                    if triage_last_hour else "Idle — awaiting new admissions"
                ),
                "decisions_total": triage_total,
            },
            {
                "agent_type": "BED",
                "load_pct": bed_load_pct,
                "caption": f"{occupied_beds}/{total_beds} beds occupied" if total_beds else "No beds configured",
            },
            {
                "agent_type": "DOCTOR",
                "load_pct": doctor_load_pct,
                "caption": f"{available_doctors}/{total_doctors} doctors available" if total_doctors else "No doctors configured",
            },
            {
                "agent_type": "RESOURCE",
                "load_pct": resource_load_pct,
                "caption": (
                    f"{len(low_stock)} resource(s) below threshold" if low_stock else "All resources nominal"
                ) if resources else "No resources configured",
            },
        ],
    }
