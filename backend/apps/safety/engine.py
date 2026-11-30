from apps.safety.models import SafetyRule, SafetyDecision

CORE_SAFETY_RULES = [
    {
        "rule_code": "SR-001",
        "name": "Double Allocation Prevention",
        "category": "ALLOCATION",
        "action_on_trigger": "BLOCK",
        "description": "Prevents a bed from being concurrently assigned to multiple patients.",
        "protected": True,
        "active": True,
    },
    {
        "rule_code": "SR-002",
        "name": "Critical Priority Unassigned Escalation",
        "category": "TRIAGE_ESCALATION",
        "action_on_trigger": "ESCALATE",
        "description": "Escalates P1 critical patients when no immediate bed proposal is available.",
        "protected": True,
        "active": True,
    },
    {
        "rule_code": "SR-009",
        "name": "Vitals Threshold Bypass Override",
        "category": "CLINICAL_SAFETY",
        "action_on_trigger": "OVERRIDE",
        "description": "Forces P1 priority when SpO2 < 92% regardless of lower vital sign scores.",
        "protected": True,
        "active": True,
    },
    {
        "rule_code": "SR-015",
        "name": "Agent Handover Drift Monitoring",
        "category": "AUDIT",
        "action_on_trigger": "FLAG",
        "description": "Audits parameter changes during inter-agent message passing.",
        "protected": True,
        "active": False,
    },
    {
        "rule_code": "SR-021",
        "name": "Patient Privacy Masking",
        "category": "PRIVACY",
        "action_on_trigger": "MASK",
        "description": "Masks patient PII for non-clinical roles.",
        "protected": True,
        "active": True,
    },
]


def ensure_core_safety_rules(hospital_id=None):
    for r_data in CORE_SAFETY_RULES:
        SafetyRule.objects.get_or_create(
            rule_code=r_data["rule_code"],
            defaults={
                "name": r_data["name"],
                "category": r_data["category"],
                "action_on_trigger": r_data["action_on_trigger"],
                "description": r_data["description"],
                "protected": r_data["protected"],
                "active": r_data["active"],
                "hospital_id": hospital_id,
            }
        )


def evaluate_vitals_threshold_bypass(patient: dict, triage_action: dict) -> dict | None:
    try:
        rule = SafetyRule.objects.get(rule_code="SR-009", active=True)
    except SafetyRule.DoesNotExist:
        return None

    spo2 = patient.get("spo2")
    priority = triage_action.get("priority")

    if spo2 is not None and spo2 < 92 and priority != "P1":
        rule.trigger_count += 1
        rule.save()
        original_priority = priority
        triage_action["priority"] = "P1"
        triage_action["severity_score"] = max(triage_action.get("severity_score", 0.0), 92.0)
        reason = (
            f"SpO2 ({spo2}%) below critical threshold of 92%. "
            f"Deterministic score assigned {original_priority}; safety engine forced P1 override."
        )
        return {
            "rule_id": str(rule.id),
            "rule_code": rule.rule_code,
            "rule_name": rule.name,
            "event_type": "OVERRIDDEN",
            "action_taken": "OVERRIDDEN",
            "reason": reason,
        }
    return None


def evaluate_double_allocation(still_available: bool) -> dict | None:
    try:
        rule = SafetyRule.objects.get(rule_code="SR-001", active=True)
    except SafetyRule.DoesNotExist:
        return None

    if not still_available:
        rule.trigger_count += 1
        rule.save()
        return {
            "rule_id": str(rule.id),
            "rule_code": rule.rule_code,
            "rule_name": rule.name,
            "event_type": "BLOCKED",
            "action_taken": "REJECTED",
            "reason": "Proposed bed was reserved by a concurrent request between proposal and commit. Blocking double allocation.",
        }
    return None


def evaluate_critical_priority_unassigned(priority: str, bed_id) -> dict | None:
    try:
        rule = SafetyRule.objects.get(rule_code="SR-002", active=True)
    except SafetyRule.DoesNotExist:
        return None

    if priority == "P1" and not bed_id:
        rule.trigger_count += 1
        rule.save()
        return {
            "rule_id": str(rule.id),
            "rule_code": rule.rule_code,
            "rule_name": rule.name,
            "event_type": "BLOCKED",
            "action_taken": "ESCALATED",
            "reason": "P1 (critical) patient has no bed proposal. Escalating to Conflict Center instead of silently queuing.",
        }
    return None
