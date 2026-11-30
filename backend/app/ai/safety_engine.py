"""Deterministic Safety Engine.

Every rule here is explicit, auditable code - not a learned or fuzzy model.
Rules corresponding to the ones shown in the Safety & Trust Center UI:

  SR-001  Double Allocation        - a bed can never be committed to two patients
  SR-002  Critical Priority        - P1 patients cannot be silently left unassigned
  SR-009  Vitals Threshold Bypass  - critically low SpO2 forces re-triage to P1
  SR-015  Agent Handover Drift     - reserved for future multi-agent handover
                                     auditing; shipped disabled (as in the UI)
  SR-021  Patient Privacy Mask     - restricts PII exposure for non-clinical roles

NOTE: These are prototype research rules. They are NOT a clinically validated
safety system and must not be used for real patient care decisions.
"""
from sqlalchemy.orm import Session

from app.models import SafetyRule


def get_active_rule(db: Session, rule_code: str) -> SafetyRule | None:
    rule = db.query(SafetyRule).filter(SafetyRule.rule_code == rule_code).first()
    if rule and rule.active:
        return rule
    return None


def bump_trigger(db: Session, rule: SafetyRule):
    rule.trigger_count += 1


def evaluate_vitals_threshold_bypass(db: Session, patient: dict, triage_action: dict) -> dict | None:
    """SR-009: if SpO2 is critically low but the deterministic score still
    produced a low priority (e.g. other vitals looked fine), force P1 and
    record why. Mirrors the UI's worked example override.
    """
    rule = get_active_rule(db, "SR-009")
    if rule is None:
        return None

    spo2 = patient["spo2"]
    priority = triage_action["priority"]
    if spo2 < 92 and priority not in ("P1",):
        bump_trigger(db, rule)
        original_priority = priority
        triage_action["priority"] = "P1"
        triage_action["severity_score"] = max(triage_action["severity_score"], 92.0)
        reason = (
            f"SpO2 ({spo2}%) below critical threshold of 92% in the latest reading. "
            f"Deterministic score under-weighted acute respiratory risk "
            f"(would have assigned {original_priority}); forcing P1."
        )
        return {
            "rule_id": rule.id,
            "event_type": "OVERRIDDEN",
            "reason": reason,
        }
    return None


def evaluate_critical_priority_unassigned(db: Session, priority: str, bed_id) -> dict | None:
    """SR-002: a P1 patient must never be left with no bed proposal without
    an explicit escalation being raised.
    """
    rule = get_active_rule(db, "SR-002")
    if rule is None:
        return None
    if priority == "P1" and bed_id is None:
        bump_trigger(db, rule)
        return {
            "rule_id": rule.id,
            "event_type": "BLOCKED",
            "reason": "P1 (critical) patient has no bed proposal. Escalating to Conflict Center instead of silently queuing.",
        }
    return None


def evaluate_double_allocation(db: Session, still_available: bool) -> dict | None:
    """SR-001: confirms, inside the reservation transaction, that the bed the
    Bed Agent proposed is still actually available. If another request won
    the race, this blocks the double-booking.
    """
    rule = get_active_rule(db, "SR-001")
    if rule is None:
        return None
    if not still_available:
        bump_trigger(db, rule)
        return {
            "rule_id": rule.id,
            "event_type": "BLOCKED",
            "reason": "Proposed bed was reserved by a concurrent request between proposal and commit. Blocking double allocation.",
        }
    return None


def mask_patient_for_role(patient_dict: dict, db: Session, role: str) -> dict:
    """SR-021: Patient Privacy Mask - restricted roles never see exact
    identifying details, only the operationally-relevant fields.
    """
    if role not in ("RESEARCHER", "DATA_MANAGER"):
        return patient_dict

    rule = get_active_rule(db, "SR-021")
    masked = dict(patient_dict)
    age = masked.get("age")
    if age is not None:
        band_start = (age // 10) * 10
        masked["age"] = f"{band_start}-{band_start + 9}"
    masked["public_patient_code"] = masked["public_patient_code"][:4] + "***"
    if rule:
        bump_trigger(db, rule)
    return masked
