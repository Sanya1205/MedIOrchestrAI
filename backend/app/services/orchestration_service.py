import uuid
from sqlalchemy.orm import Session

from app.models import Patient, Bed, Doctor, Resource, AgentDecision, Conflict, SafetyEvent, AuditLog, XAIExplanation
from app.agents.triage_agent import run_triage_agent
from app.agents.bed_agent import run_bed_agent
from app.agents.doctor_agent import run_doctor_agent
from app.agents.resource_agent import run_resource_agent
from app.ai import safety_engine
from app.ai.conflict_resolver import resolve_bed_contention
from app.ai import xai_engine


def _patient_to_dict(p: Patient) -> dict:
    return {
        "id": p.id,
        "age": p.age,
        "gender": p.gender,
        "department": p.department,
        "heart_rate": p.heart_rate,
        "spo2": p.spo2,
        "systolic_bp": p.systolic_bp,
        "diastolic_bp": p.diastolic_bp,
        "temperature": p.temperature,
        "symptoms": p.symptoms or [],
        "emergency_status": p.emergency_status,
    }


def run_full_assessment(db: Session, hospital_id: uuid.UUID, patient: Patient, actor_user_id: uuid.UUID) -> dict:
    decisions: list[AgentDecision] = []
    conflicts_out: list[dict] = []
    safety_events_out: list[dict] = []

    patient_dict = _patient_to_dict(patient)

    # 1. TRIAGE ------------------------------------------------------------
    triage_result = run_triage_agent(patient_dict)
    safety_hit = safety_engine.evaluate_vitals_threshold_bypass(db, patient_dict, triage_result.proposed_action)
    if safety_hit:
        event = SafetyEvent(
            hospital_id=hospital_id,
            patient_id=patient.id,
            rule_id=safety_hit["rule_id"],
            proposed_action=triage_result.proposed_action,
            final_action=triage_result.proposed_action,
            event_type=safety_hit["event_type"],
            reason=safety_hit["reason"],
        )
        db.add(event)
        safety_events_out.append({"event_type": event.event_type, "reason": event.reason, "stage": "TRIAGE"})

    patient.severity_score = triage_result.proposed_action["severity_score"]
    patient.priority = triage_result.proposed_action["priority"]

    triage_decision = AgentDecision(
        hospital_id=hospital_id,
        patient_id=patient.id,
        agent_type="TRIAGE",
        input_snapshot={k: v for k, v in patient_dict.items() if k != "id"},
        proposed_action=triage_result.proposed_action,
        reasons=triage_result.reasons,
        confidence=triage_result.confidence,
        status="APPROVED",
    )
    db.add(triage_decision)
    decisions.append(triage_decision)

    priority = patient.priority

    # 2. BED -----------------------------------------------------------------
    available_beds = [
        {"id": str(b.id), "public_bed_code": b.public_bed_code, "department": b.department}
        for b in db.query(Bed).filter(Bed.hospital_id == hospital_id, Bed.status == "AVAILABLE").all()
    ]
    bed_result = run_bed_agent(patient_dict, priority, available_beds)
    bed_id_str = bed_result.proposed_action.get("bed_id")
    bed_status = "PROPOSED"
    assigned_bed = None

    if bed_id_str:
        candidate_bed = db.get(Bed, uuid.UUID(bed_id_str))
        still_available = candidate_bed is not None and candidate_bed.status == "AVAILABLE"
        block = safety_engine.evaluate_double_allocation(db, still_available)
        if block:
            safety_events_out.append({"event_type": block["event_type"], "reason": block["reason"], "stage": "BED"})
            db.add(SafetyEvent(
                hospital_id=hospital_id, patient_id=patient.id,
                rule_id=block["rule_id"], proposed_action=bed_result.proposed_action,
                final_action={}, event_type=block["event_type"], reason=block["reason"],
            ))
            bed_id_str = None
            bed_status = "BLOCKED"
        else:
            candidate_bed.status = "RESERVED"
            candidate_bed.reserved_patient_id = patient.id
            patient.assigned_bed_id = candidate_bed.id
            assigned_bed = candidate_bed
            bed_status = "APPROVED"

    unassigned_hit = safety_engine.evaluate_critical_priority_unassigned(db, priority, bed_id_str)
    if unassigned_hit:
        conflict_payload = resolve_bed_contention(db, hospital_id, patient.department, patient.id)
        conflict = Conflict(
            hospital_id=hospital_id,
            conflict_type=conflict_payload["conflict_type"],
            competing_requests=conflict_payload["competing_requests"],
            resolution=conflict_payload["resolution"],
            status="ESCALATED",
        )
        db.add(conflict)
        conflicts_out.append({
            "conflict_type": conflict.conflict_type,
            "status": conflict.status,
            "resolution": conflict.resolution,
        })
        db.add(SafetyEvent(
            hospital_id=hospital_id, patient_id=patient.id,
            rule_id=unassigned_hit["rule_id"], proposed_action=bed_result.proposed_action,
            final_action={}, event_type=unassigned_hit["event_type"], reason=unassigned_hit["reason"],
        ))
        safety_events_out.append({"event_type": unassigned_hit["event_type"], "reason": unassigned_hit["reason"], "stage": "BED"})
    elif bed_id_str is None:
        conflict_payload = resolve_bed_contention(db, hospital_id, patient.department, patient.id)
        if conflict_payload["competing_requests"]:
            conflict = Conflict(
                hospital_id=hospital_id,
                conflict_type=conflict_payload["conflict_type"],
                competing_requests=conflict_payload["competing_requests"],
                resolution=conflict_payload["resolution"],
                status="ACTIVE",
            )
            db.add(conflict)
            conflicts_out.append({
                "conflict_type": conflict.conflict_type,
                "status": conflict.status,
                "resolution": conflict.resolution,
            })

    bed_decision = AgentDecision(
        hospital_id=hospital_id, patient_id=patient.id, agent_type="BED",
        input_snapshot={"priority": priority, "department": patient.department},
        proposed_action=bed_result.proposed_action, reasons=bed_result.reasons,
        confidence=bed_result.confidence, status=bed_status,
    )
    db.add(bed_decision)
    decisions.append(bed_decision)

    # 3. DOCTOR ----------------------------------------------------------------
    available_doctors = [
        {
            "id": str(d.id), "display_name": d.display_name, "specialty": d.specialty,
            "availability": d.availability, "workload": d.workload, "max_workload": d.max_workload,
        }
        for d in db.query(Doctor).filter(Doctor.hospital_id == hospital_id).all()
    ]
    doctor_result = run_doctor_agent(patient_dict, available_doctors)
    doctor_id_str = doctor_result.proposed_action.get("doctor_id")
    doctor_status = "PROPOSED"
    if doctor_id_str:
        chosen_doctor = db.get(Doctor, uuid.UUID(doctor_id_str))
        if chosen_doctor and chosen_doctor.workload < chosen_doctor.max_workload:
            chosen_doctor.workload += 1
            patient.assigned_doctor_id = chosen_doctor.id
            doctor_status = "APPROVED"

    doctor_decision = AgentDecision(
        hospital_id=hospital_id, patient_id=patient.id, agent_type="DOCTOR",
        input_snapshot={"department": patient.department},
        proposed_action=doctor_result.proposed_action, reasons=doctor_result.reasons,
        confidence=doctor_result.confidence, status=doctor_status,
    )
    db.add(doctor_decision)
    decisions.append(doctor_decision)

    # 4. RESOURCE ----------------------------------------------------------------
    resources = [
        {
            "id": str(r.id), "resource_type": r.resource_type,
            "available_quantity": r.available_quantity, "critical_threshold": r.critical_threshold,
        }
        for r in db.query(Resource).filter(Resource.hospital_id == hospital_id).all()
    ]
    resource_result = run_resource_agent(patient_dict, priority, resources)
    resource_status = "PROPOSED"
    if assigned_bed is not None and resource_result.proposed_action.get("reservations"):
        resource_status = "APPROVED"
        for res_id in resource_result.proposed_action["reservations"]:
            res_row = db.get(Resource, uuid.UUID(res_id))
            if res_row and res_row.available_quantity > 0:
                res_row.available_quantity -= 1
                if res_row.available_quantity <= res_row.critical_threshold:
                    res_row.status = "CRITICAL" if res_row.available_quantity == 0 else "WARNING"

    resource_decision = AgentDecision(
        hospital_id=hospital_id, patient_id=patient.id, agent_type="RESOURCE",
        input_snapshot={"priority": priority},
        proposed_action=resource_result.proposed_action, reasons=resource_result.reasons,
        confidence=resource_result.confidence, status=resource_status,
    )
    db.add(resource_decision)
    decisions.append(resource_decision)

    # 5. COORDINATOR -----------------------------------------------------------
    final_plan = {
        "priority": priority,
        "bed_id": str(patient.assigned_bed_id) if patient.assigned_bed_id else None,
        "doctor_id": str(patient.assigned_doctor_id) if patient.assigned_doctor_id else None,
        "resource_reservations": resource_result.proposed_action.get("reservations", []),
        "shortages": resource_result.proposed_action.get("shortages", []),
    }
    avg_confidence = round(
        sum([triage_result.confidence, bed_result.confidence, doctor_result.confidence, resource_result.confidence]) / 4, 3
    )
    coordinator_decision = AgentDecision(
        hospital_id=hospital_id, patient_id=patient.id, agent_type="COORDINATOR",
        input_snapshot={"priority": priority},
        proposed_action=final_plan,
        reasons=["Combined proposals from Triage, Bed, Doctor and Resource agents"],
        confidence=avg_confidence, status="APPROVED",
    )
    db.add(coordinator_decision)
    decisions.append(coordinator_decision)

    patient.status = "ADMITTED" if patient.assigned_bed_id else "TRIAGED"

    db.add(AuditLog(
        hospital_id=hospital_id, user_id=actor_user_id, action="PATIENT_ASSESSED",
        entity_type="patient", entity_id=str(patient.id),
        log_metadata={"priority": priority, "bed_assigned": bool(patient.assigned_bed_id)},
    ))

    db.commit()
    for d in decisions:
        db.refresh(d)
    db.refresh(patient)

    # Every persisted decision gets a matching, real (never fabricated) XAI
    # explanation - Mode A factor contributions for TRIAGE, prose-over-real-
    # reasons for the rest. See app/ai/xai_engine.py for why Mode B (SHAP)
    # is deliberately not attempted here.
    for d in decisions:
        explanation = xai_engine.generate_explanation(d.agent_type, d.reasons, d.confidence, d.proposed_action)
        db.add(XAIExplanation(
            hospital_id=hospital_id, patient_id=patient.id, decision_id=d.id,
            method=explanation["method"], feature_contributions=explanation["feature_contributions"],
            natural_language_summary=explanation["natural_language_summary"],
            model_version=explanation["model_version"],
        ))
    db.commit()

    return {"patient": patient, "decisions": decisions, "conflicts": conflicts_out, "safety_events": safety_events_out}
