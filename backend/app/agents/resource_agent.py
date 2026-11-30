from app.agents.base_agent import AgentDecisionResult

PRIORITY_RESOURCE_NEEDS = {
    "P1": ["OXYGEN", "VENTILATOR", "MONITOR"],
    "P2": ["OXYGEN", "MONITOR"],
    "P3": ["MONITOR"],
    "P4": [],
}


def run_resource_agent(patient: dict, priority: str, resources: list[dict]) -> AgentDecisionResult:
    """`resources` must already be scoped to the patient's hospital."""
    needed = PRIORITY_RESOURCE_NEEDS.get(priority, [])
    reasons: list[str] = []
    reservations = []
    shortages = []

    by_type = {r["resource_type"]: r for r in resources}
    for need in needed:
        res = by_type.get(need)
        if res is None:
            shortages.append(need)
            reasons.append(f"No inventory record for {need}")
            continue
        if res["available_quantity"] <= 0:
            shortages.append(need)
            reasons.append(f"{need} out of stock (0 available)")
        elif res["available_quantity"] <= res["critical_threshold"]:
            reservations.append(res["id"])
            reasons.append(f"{need} reserved but at critical threshold ({res['available_quantity']} left)")
        else:
            reservations.append(res["id"])
            reasons.append(f"{need} reserved ({res['available_quantity']} available)")

    confidence = 0.95 if not shortages else max(0.3, 0.9 - 0.2 * len(shortages))

    return AgentDecisionResult(
        agent_type="RESOURCE",
        input_snapshot={"patient_id": str(patient["id"]), "priority": priority, "needed": needed},
        proposed_action={"reservations": reservations, "shortages": shortages},
        reasons=reasons or ["No critical resources required for this priority"],
        confidence=confidence,
    )
