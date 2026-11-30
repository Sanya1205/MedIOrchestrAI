from app.agents.base_agent import AgentDecisionResult

DEPARTMENT_SPECIALTY_MAP = {
    "ICU": ["Critical Care", "Pulmonology", "General Medicine"],
    "EMERGENCY": ["Emergency Medicine", "Trauma Surgery", "General Medicine"],
    "GENERAL_WARD": ["General Medicine", "Internal Medicine"],
    "ISOLATION": ["Infectious Disease", "General Medicine"],
}


def run_doctor_agent(patient: dict, available_doctors: list[dict]) -> AgentDecisionResult:
    """`available_doctors` must already be scoped to the patient's hospital."""
    reasons: list[str] = []
    preferred_specialties = DEPARTMENT_SPECIALTY_MAP.get(patient.get("department"), ["General Medicine"])

    def is_under_capacity(doc):
        return doc["workload"] < doc["max_workload"] and doc["availability"] == "AVAILABLE"

    candidates = [
        d for d in available_doctors
        if d["specialty"] in preferred_specialties and is_under_capacity(d)
    ]
    if not candidates:
        candidates = [d for d in available_doctors if is_under_capacity(d)]
        if candidates:
            reasons.append("No specialty match available; assigning next available doctor")

    if not candidates:
        return AgentDecisionResult(
            agent_type="DOCTOR",
            input_snapshot={"patient_id": str(patient["id"]), "department": patient.get("department")},
            proposed_action={"doctor_id": None, "alternatives": []},
            reasons=["No doctors currently available under capacity"],
            confidence=0.35,
        )

    candidates.sort(key=lambda d: d["workload"])
    chosen = candidates[0]
    alternatives = [c["id"] for c in candidates[1:3]]
    reasons.append(
        f"Selected {chosen['display_name']} ({chosen['specialty']}), workload {chosen['workload']}/{chosen['max_workload']}"
    )

    return AgentDecisionResult(
        agent_type="DOCTOR",
        input_snapshot={"patient_id": str(patient["id"]), "department": patient.get("department")},
        proposed_action={"doctor_id": chosen["id"], "doctor_name": chosen["display_name"], "alternatives": alternatives},
        reasons=reasons,
        confidence=0.88 if len(candidates) > 1 else 0.65,
    )
