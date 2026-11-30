import uuid
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import AgentDecision, Patient, XAIExplanation, SafetyEvent, SafetyRule
from app.schemas.xai import XAIDecisionListItem, XAIDecisionDetail, SafetyRuleTouchpoint
from app.api.deps import get_auth_context, AuthContext

router = APIRouter(prefix="/api/xai", tags=["xai"])


def _list_item(decision: AgentDecision, patient: Patient, explanation: XAIExplanation | None) -> XAIDecisionListItem:
    return XAIDecisionListItem(
        decision_id=decision.id,
        patient_id=patient.id,
        patient_code=patient.public_patient_code,
        agent_type=decision.agent_type,
        priority=patient.priority,
        confidence=decision.confidence,
        status=decision.status,
        natural_language_summary=explanation.natural_language_summary if explanation else "",
        created_at=decision.created_at,
    )


@router.get("/decisions", response_model=list[XAIDecisionListItem])
def list_decisions(
    limit: int = 30,
    agent_type: str | None = None,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(get_auth_context),
):
    query = db.query(AgentDecision).filter(AgentDecision.hospital_id == ctx.hospital_id)
    if agent_type:
        query = query.filter(AgentDecision.agent_type == agent_type)
    decisions = query.order_by(AgentDecision.created_at.desc()).limit(limit).all()

    if not decisions:
        return []

    patient_ids = {d.patient_id for d in decisions}
    patients = {p.id: p for p in db.query(Patient).filter(Patient.id.in_(patient_ids)).all()}

    decision_ids = [d.id for d in decisions]
    explanations = {
        e.decision_id: e
        for e in db.query(XAIExplanation).filter(XAIExplanation.decision_id.in_(decision_ids)).all()
    }

    return [
        _list_item(d, patients[d.patient_id], explanations.get(d.id))
        for d in decisions
        if d.patient_id in patients
    ]


@router.get("/decisions/{decision_id}", response_model=XAIDecisionDetail)
def get_decision_detail(decision_id: uuid.UUID, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    decision = db.get(AgentDecision, decision_id)
    if decision is None or decision.hospital_id != ctx.hospital_id:
        raise HTTPException(status_code=404, detail="Decision not found")

    patient = db.get(Patient, decision.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Decision not found")

    explanation = db.query(XAIExplanation).filter(XAIExplanation.decision_id == decision.id).first()
    if explanation is None:
        raise HTTPException(status_code=404, detail="No explanation recorded for this decision")

    # Safety events from the same assessment run: same patient, created
    # within a couple seconds of this decision (all 5 decisions in one
    # run_full_assessment() call share a tight timestamp window).
    window_start = decision.created_at - timedelta(seconds=3)
    window_end = decision.created_at + timedelta(seconds=3)
    events = (
        db.query(SafetyEvent)
        .filter(
            SafetyEvent.hospital_id == ctx.hospital_id,
            SafetyEvent.patient_id == patient.id,
            SafetyEvent.created_at >= window_start,
            SafetyEvent.created_at <= window_end,
        )
        .all()
    )
    rule_ids = {e.rule_id for e in events if e.rule_id}
    rules = {r.id: r for r in db.query(SafetyRule).filter(SafetyRule.id.in_(rule_ids)).all()} if rule_ids else {}
    touchpoints = [
        SafetyRuleTouchpoint(
            event_type=e.event_type, reason=e.reason,
            rule_code=rules[e.rule_id].rule_code if e.rule_id in rules else None,
        )
        for e in events
    ]

    coordinator_item = None
    if decision.agent_type != "COORDINATOR":
        coordinator_decision = (
            db.query(AgentDecision)
            .filter(
                AgentDecision.hospital_id == ctx.hospital_id,
                AgentDecision.patient_id == patient.id,
                AgentDecision.agent_type == "COORDINATOR",
                AgentDecision.created_at >= window_start,
                AgentDecision.created_at <= window_end,
            )
            .first()
        )
        if coordinator_decision:
            coord_explanation = (
                db.query(XAIExplanation)
                .filter(XAIExplanation.decision_id == coordinator_decision.id)
                .first()
            )
            coordinator_item = _list_item(coordinator_decision, patient, coord_explanation)

    return XAIDecisionDetail(
        decision_id=decision.id,
        patient_id=patient.id,
        patient_code=patient.public_patient_code,
        agent_type=decision.agent_type,
        proposed_action=decision.proposed_action,
        reasons=decision.reasons,
        confidence=decision.confidence,
        status=decision.status,
        created_at=decision.created_at,
        method=explanation.method,
        feature_contributions=explanation.feature_contributions,
        natural_language_summary=explanation.natural_language_summary,
        model_version=explanation.model_version,
        safety_touchpoints=touchpoints,
        coordinator_decision=coordinator_item,
    )
