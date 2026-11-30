from apps.agents.triage import AgentDecisionResult

PRIORITY_DEPARTMENT_PREFERENCE = {
    "P1": ["ICU", "EMERGENCY"],
    "P2": ["EMERGENCY", "ICU", "GENERAL_WARD"],
    "P3": ["GENERAL_WARD", "EMERGENCY"],
    "P4": ["GENERAL_WARD"],
}


def run_bed_agent(patient: dict, priority: str, available_beds: list[dict]) -> AgentDecisionResult:
    reasons: list[str] = []

    if not available_beds:
        return AgentDecisionResult(
            agent_type="BED",
            input_snapshot={"patient_id": str(patient.get("id", "")), "priority": priority},
            proposed_action={"bed_id": None, "alternatives": []},
            reasons=["No bed capacity or available beds detected in dataset"],
            confidence=0.3,
            status="UNAVAILABLE",
        )

    preferred_departments = PRIORITY_DEPARTMENT_PREFERENCE.get(priority, ["GENERAL_WARD"])

    candidates = [b for b in available_beds if b.get("department") == patient.get("department")]
    if not candidates:
        for dept in preferred_departments:
            candidates = [b for b in available_beds if b.get("department") == dept]
            if candidates:
                reasons.append(f"No bed in requested department; falling back to {dept}")
                break

    if not candidates:
        return AgentDecisionResult(
            agent_type="BED",
            input_snapshot={"patient_id": str(patient.get("id", "")), "priority": priority},
            proposed_action={"bed_id": None, "alternatives": []},
            reasons=["No available beds matching priority/department"],
            confidence=0.4,
            status="PROPOSED",
        )

    chosen = candidates[0]
    alternatives = [str(c["id"]) for c in candidates[1:4]]
    reasons.append(f"Selected bed {chosen.get('public_bed_code', chosen.get('id'))} in {chosen.get('department')}")

    return AgentDecisionResult(
        agent_type="BED",
        input_snapshot={"patient_id": str(patient.get("id", "")), "priority": priority},
        proposed_action={"bed_id": str(chosen["id"]), "bed_code": chosen.get("public_bed_code", ""), "alternatives": alternatives},
        reasons=reasons,
        confidence=0.9 if len(candidates) > 1 else 0.7,
        status="PROPOSED",
    )
