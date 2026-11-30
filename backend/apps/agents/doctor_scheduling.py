from apps.agents.triage import AgentDecisionResult

DEPARTMENT_SPECIALTY_MAP = {
    "ICU": ["Critical Care", "Pulmonology", "General Medicine"],
    "EMERGENCY": ["Emergency Medicine", "Trauma Surgery", "General Medicine"],
    "GENERAL_WARD": ["General Medicine", "Internal Medicine"],
    "ISOLATION": ["Infectious Disease", "General Medicine"],
}


def run_doctor_agent(patient: dict, available_doctors: list[dict]) -> AgentDecisionResult:
    reasons: list[str] = []

    if not available_doctors:
        return AgentDecisionResult(
            agent_type="DOCTOR",
            input_snapshot={"patient_id": str(patient.get("id", "")), "department": patient.get("department")},
            proposed_action={"doctor_id": None, "alternatives": []},
            reasons=["No doctor/physician records detected in dataset"],
            confidence=0.3,
            status="UNAVAILABLE",
        )

    preferred_specialties = DEPARTMENT_SPECIALTY_MAP.get(patient.get("department"), ["General Medicine"])

    def is_under_capacity(doc):
        w = doc.get("workload", 0)
        mw = doc.get("max_workload", 6)
        avail = doc.get("availability", "AVAILABLE")
        return w < mw and avail == "AVAILABLE"

    candidates = [
        d for d in available_doctors
        if d.get("specialty") in preferred_specialties and is_under_capacity(d)
    ]
    if not candidates:
        candidates = [d for d in available_doctors if is_under_capacity(d)]
        if candidates:
            reasons.append("No exact specialty match available; assigning next available doctor")

    if not candidates:
        return AgentDecisionResult(
            agent_type="DOCTOR",
            input_snapshot={"patient_id": str(patient.get("id", "")), "department": patient.get("department")},
            proposed_action={"doctor_id": None, "alternatives": []},
            reasons=["No doctors currently available under capacity"],
            confidence=0.35,
            status="PROPOSED",
        )

    candidates.sort(key=lambda d: d.get("workload", 0))
    chosen = candidates[0]
    alternatives = [str(c["id"]) for c in candidates[1:3]]
    reasons.append(
        f"Selected {chosen.get('display_name', chosen.get('id'))} ({chosen.get('specialty')}), workload {chosen.get('workload', 0)}/{chosen.get('max_workload', 6)}"
    )

    return AgentDecisionResult(
        agent_type="DOCTOR",
        input_snapshot={"patient_id": str(patient.get("id", "")), "department": patient.get("department")},
        proposed_action={"doctor_id": str(chosen["id"]), "doctor_name": chosen.get("display_name", ""), "alternatives": alternatives},
        reasons=reasons,
        confidence=0.88 if len(candidates) > 1 else 0.65,
        status="PROPOSED",
    )
