"""Core system bootstrap data.

Unlike app/seed.py (which creates DEMO hospitals/users/patients for local
development), this module creates data that must exist in every
environment - including production - for the Safety Engine to function at
all. The five rules below are the same ones surfaced in the Safety & Trust
Center UI (SR-001, SR-002, SR-009, SR-015, SR-021).
"""
from sqlalchemy.orm import Session

from app.models import SafetyRule

CORE_SAFETY_RULES = [
    ("SR-001", "Double Allocation", "RESOURCE", True, True),
    ("SR-002", "Critical Priority", "CLINICAL", True, True),
    ("SR-009", "Vitals Threshold Bypass", "CLINICAL", True, True),
    ("SR-015", "Agent Handover Drift", "AI_MODEL", True, False),
    ("SR-021", "Patient Privacy Mask", "ETHICS", True, True),
]


def ensure_core_safety_rules(db: Session) -> None:
    existing_codes = {r.rule_code for r in db.query(SafetyRule).all()}
    for code, name, category, protected, active in CORE_SAFETY_RULES:
        if code not in existing_codes:
            db.add(SafetyRule(
                rule_code=code, name=name, category=category,
                protected=protected, active=active, hospital_id=None,
            ))
    db.commit()
