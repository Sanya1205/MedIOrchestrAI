import uuid
from sqlalchemy.orm import Session

from app.models import Patient


def resolve_bed_contention(db: Session, hospital_id: uuid.UUID, department: str, requesting_patient_id: uuid.UUID) -> dict:
    """Ranks every currently-unassigned patient in this hospital/department by
    severity (desc) then arrival time (asc), and reports where the requesting
    patient sits in that queue plus the full competing set - so a losing
    request is never silently dropped, it's given a transparent position and
    rationale.
    """
    competitors = (
        db.query(Patient)
        .filter(
            Patient.hospital_id == hospital_id,
            Patient.department == department,
            Patient.assigned_bed_id.is_(None),
            Patient.status.in_(["WAITING", "TRIAGED"]),
        )
        .all()
    )

    ranked = sorted(
        competitors,
        key=lambda p: (-(p.severity_score or 0), p.created_at),
    )

    competing_requests = [
        {
            "patient_id": str(p.id),
            "public_patient_code": p.public_patient_code,
            "priority": p.priority,
            "severity_score": p.severity_score,
            "created_at": p.created_at.isoformat(),
        }
        for p in ranked
    ]

    position = next((i for i, p in enumerate(ranked) if p.id == requesting_patient_id), None)

    resolution = {
        "queue_position": (position + 1) if position is not None else None,
        "queue_length": len(ranked),
        "reasoning": (
            "Ranked by severity score (desc) then arrival time (asc). "
            "No bed is currently available in this department; the patient "
            "will be reassessed automatically as soon as a bed frees or a "
            "higher-priority conflict is resolved."
        ),
    }

    return {
        "conflict_type": "BED_CONTENTION",
        "competing_requests": competing_requests,
        "resolution": resolution,
    }
