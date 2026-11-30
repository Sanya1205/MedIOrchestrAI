from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Patient, Bed, Conflict, AgentDecision
from app.api.deps import get_auth_context, AuthContext

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    hid = ctx.hospital_id

    waiting_patients = db.query(Patient).filter(Patient.hospital_id == hid, Patient.status == "WAITING").count()
    critical_patients = db.query(Patient).filter(Patient.hospital_id == hid, Patient.priority == "P1", Patient.status != "DISCHARGED").count()

    total_beds = db.query(Bed).filter(Bed.hospital_id == hid).count()
    occupied = db.query(Bed).filter(Bed.hospital_id == hid, Bed.status.in_(["OCCUPIED", "RESERVED"])).count()
    bed_utilization_pct = round((occupied / total_beds) * 100, 1) if total_beds else 0.0

    active_conflicts = db.query(Conflict).filter(Conflict.hospital_id == hid, Conflict.status == "ACTIVE").count()

    admitted = (
        db.query(Patient)
        .filter(Patient.hospital_id == hid, Patient.status.in_(["ADMITTED", "TRIAGED", "DISCHARGED"]))
        .all()
    )
    if admitted:
        wait_minutes = [
            (p.updated_at - p.created_at).total_seconds() / 60 for p in admitted
        ]
        avg_wait = round(sum(wait_minutes) / len(wait_minutes), 1)
    else:
        avg_wait = 0.0

    recent_activity = (
        db.query(AgentDecision)
        .filter(AgentDecision.hospital_id == hid)
        .order_by(AgentDecision.created_at.desc())
        .limit(10)
        .all()
    )

    by_department = {}
    for dept in ["ICU", "EMERGENCY", "GENERAL_WARD", "ISOLATION"]:
        dept_total = db.query(Bed).filter(Bed.hospital_id == hid, Bed.department == dept).count()
        dept_used = db.query(Bed).filter(Bed.hospital_id == hid, Bed.department == dept, Bed.status.in_(["OCCUPIED", "RESERVED"])).count()
        by_department[dept] = round((dept_used / dept_total) * 100, 1) if dept_total else 0.0

    return {
        "waiting_patients": waiting_patients,
        "critical_patients": critical_patients,
        "bed_utilization_pct": bed_utilization_pct,
        "active_conflicts": active_conflicts,
        "agents_active": 5,
        "agents_total": 5,
        "avg_waiting_minutes": avg_wait,
        "capacity_by_department": by_department,
        "recent_activity": [
            {
                "agent_type": a.agent_type,
                "created_at": a.created_at.isoformat(),
                "confidence": a.confidence,
                "status": a.status,
                "summary": (a.reasons or ["-"])[0],
            }
            for a in recent_activity
        ],
    }
