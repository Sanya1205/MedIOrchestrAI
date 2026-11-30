from app.agents.base_agent import AgentDecisionResult

PRIORITY_DEPARTMENT_PREFERENCE = {
    "P1": ["ICU", "EMERGENCY"],
    "P2": ["EMERGENCY", "ICU", "GENERAL_WARD"],
    "P3": ["GENERAL_WARD", "EMERGENCY"],
    "P4": ["GENERAL_WARD"],
}


def run_bed_agent(patient: dict, priority: str, available_beds: list[dict]) -> AgentDecisionResult:
    """`available_beds` must already be scoped to the patient's hospital and
    filtered to status == AVAILABLE by the caller. This agent never receives
    (and therefore can never allocate) another hospital's beds.
    """
    reasons: list[str] = []
    preferred_departments = PRIORITY_DEPARTMENT_PREFERENCE.get(priority, ["GENERAL_WARD"])

    candidates = [b for b in available_beds if b["department"] == patient.get("department")]
    if not candidates:
        for dept in preferred_departments:
            candidates = [b for b in available_beds if b["department"] == dept]
            if candidates:
                reasons.append(f"No bed in requested department; falling back to {dept}")
                break

    if not candidates:
        return AgentDecisionResult(
            agent_type="BED",
            input_snapshot={"patient_id": str(patient["id"]), "priority": priority},
            proposed_action={"bed_id": None, "alternatives": []},
            reasons=["No available beds matching priority/department"],
            confidence=0.4,
            status="PROPOSED",
        )

    chosen = candidates[0]
    alternatives = [c["id"] for c in candidates[1:4]]
    reasons.append(f"Selected bed {chosen['public_bed_code']} in {chosen['department']}")

    return AgentDecisionResult(
        agent_type="BED",
        input_snapshot={"patient_id": str(patient["id"]), "priority": priority},
        proposed_action={"bed_id": chosen["id"], "bed_code": chosen["public_bed_code"], "alternatives": alternatives},
        reasons=reasons,
        confidence=0.9 if len(candidates) > 1 else 0.7,
    )
