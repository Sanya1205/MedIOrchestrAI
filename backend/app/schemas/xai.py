import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class XAIDecisionListItem(BaseModel):
    decision_id: uuid.UUID
    patient_id: uuid.UUID
    patient_code: str
    agent_type: str
    priority: str | None = None
    confidence: float
    status: str
    natural_language_summary: str
    created_at: datetime


class SafetyRuleTouchpoint(BaseModel):
    event_type: str
    reason: str
    rule_code: str | None = None


class XAIDecisionDetail(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    decision_id: uuid.UUID
    patient_id: uuid.UUID
    patient_code: str
    agent_type: str
    proposed_action: dict
    reasons: list[str]
    confidence: float
    status: str
    created_at: datetime

    method: str
    feature_contributions: list[dict]
    natural_language_summary: str
    model_version: str

    safety_touchpoints: list[SafetyRuleTouchpoint]
    coordinator_decision: XAIDecisionListItem | None = None
