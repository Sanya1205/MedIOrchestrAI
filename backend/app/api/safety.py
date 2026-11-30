import uuid
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import SafetyRule, SafetyEvent, AgentDecision
from app.api.deps import get_auth_context, AuthContext, require_roles

router = APIRouter(prefix="/api/safety", tags=["safety"])


class SafetyRuleOut(BaseModel):
    id: uuid.UUID
    rule_code: str
    name: str
    category: str
    active: bool
    protected: bool
    trigger_count: int

    class Config:
        from_attributes = True


class SafetyEventOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID | None
    rule_id: uuid.UUID | None
    event_type: str
    reason: str

    class Config:
        from_attributes = True


@router.get("/rules", response_model=list[SafetyRuleOut])
def list_rules(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    # Global rules (hospital_id is null) apply everywhere; hospital-specific
    # rules are additionally scoped.
    return (
        db.query(SafetyRule)
        .filter((SafetyRule.hospital_id.is_(None)) | (SafetyRule.hospital_id == ctx.hospital_id))
        .order_by(SafetyRule.rule_code)
        .all()
    )


@router.get("/events", response_model=list[SafetyEventOut])
def list_events(limit: int = 50, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    return (
        db.query(SafetyEvent)
        .filter(SafetyEvent.hospital_id == ctx.hospital_id)
        .order_by(SafetyEvent.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/trust-score")
def trust_score(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    total_decisions = db.query(AgentDecision).filter(AgentDecision.hospital_id == ctx.hospital_id).count()
    blocked_or_overridden = (
        db.query(SafetyEvent)
        .filter(SafetyEvent.hospital_id == ctx.hospital_id, SafetyEvent.event_type.in_(["BLOCKED", "OVERRIDDEN"]))
        .count()
    )
    if total_decisions == 0:
        score = 100.0
    else:
        # Trust score rewards a low (but non-zero-tolerant) rate of unsafe
        # proposals needing intervention - i.e. the safety net catching real
        # issues shouldn't crater the score, but a high raw rate should.
        raw_rate = blocked_or_overridden / max(total_decisions, 1)
        score = max(0.0, round(100 - (raw_rate * 100 * 0.6), 1))
    return {
        "trust_score": score,
        "total_decisions": total_decisions,
        "safety_interventions": blocked_or_overridden,
    }


VALID_CATEGORIES = {"RESOURCE", "CLINICAL", "AI_MODEL", "ETHICS"}


class SafetyRuleCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    category: str

    def validate_category(self):
        if self.category not in VALID_CATEGORIES:
            raise HTTPException(status_code=422, detail=f"category must be one of {sorted(VALID_CATEGORIES)}")


class SafetyRuleUpdate(BaseModel):
    active: bool


def _next_rule_code(db: Session, ctx: AuthContext) -> str:
    existing = (
        db.query(SafetyRule)
        .filter((SafetyRule.hospital_id.is_(None)) | (SafetyRule.hospital_id == ctx.hospital_id))
        .count()
    )
    return f"SR-{existing + 1:03d}"


@router.post("/rules", response_model=SafetyRuleOut, status_code=201)
def create_rule(
    payload: SafetyRuleCreate,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "CLINICAL_REVIEWER")),
):
    payload.validate_category()
    rule = SafetyRule(
        hospital_id=ctx.hospital_id,
        rule_code=_next_rule_code(db, ctx),
        name=payload.name,
        category=payload.category,
        protected=False,  # only the 5 core rules seeded on startup are protected
        active=True,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/rules/{rule_id}", response_model=SafetyRuleOut)
def update_rule(
    rule_id: uuid.UUID,
    payload: SafetyRuleUpdate,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "CLINICAL_REVIEWER")),
):
    rule = (
        db.query(SafetyRule)
        .filter(
            SafetyRule.id == rule_id,
            (SafetyRule.hospital_id.is_(None)) | (SafetyRule.hospital_id == ctx.hospital_id),
        )
        .first()
    )
    if rule is None:
        raise HTTPException(status_code=404, detail="Safety rule not found")
    if rule.protected:
        raise HTTPException(status_code=403, detail="Protected core safety rules cannot be modified")
    rule.active = payload.active
    db.commit()
    db.refresh(rule)
    return rule
