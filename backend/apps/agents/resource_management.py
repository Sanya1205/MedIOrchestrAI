from apps.agents.triage import AgentDecisionResult

PRIORITY_RESOURCE_NEEDS = {
    "P1": ["OXYGEN", "VENTILATOR", "MONITOR"],
    "P2": ["OXYGEN", "MONITOR"],
    "P3": ["MONITOR"],
    "P4": [],
}


def run_resource_agent(patient: dict, priority: str, resources: list[dict]) -> AgentDecisionResult:
    reasons: list[str] = []
    reservations = []
    shortages = []

    if not resources:
        return AgentDecisionResult(
            agent_type="RESOURCE",
            input_snapshot={"patient_id": str(patient.get("id", "")), "priority": priority},
            proposed_action={"reservations": [], "shortages": []},
            reasons=["No resource inventory records detected in dataset"],
            confidence=0.3,
            status="UNAVAILABLE",
        )

    needed = PRIORITY_RESOURCE_NEEDS.get(priority, [])
    by_type = {r.get("resource_type"): r for r in resources}

    for need in needed:
        res = by_type.get(need)
        if res is None:
            shortages.append(need)
            reasons.append(f"No inventory record for {need}")
            continue
        avail = res.get("available_quantity", 0)
        crit = res.get("critical_threshold", 3)
        if avail <= 0:
            shortages.append(need)
            reasons.append(f"{need} out of stock (0 available)")
        elif avail <= crit:
            reservations.append(str(res["id"]))
            reasons.append(f"{need} reserved but at critical threshold ({avail} left)")
        else:
            reservations.append(str(res["id"]))
            reasons.append(f"{need} reserved ({avail} available)")

    confidence = 0.95 if not shortages else max(0.3, 0.9 - 0.2 * len(shortages))

    return AgentDecisionResult(
        agent_type="RESOURCE",
        input_snapshot={"patient_id": str(patient.get("id", "")), "priority": priority, "needed": needed},
        proposed_action={"reservations": reservations, "shortages": shortages},
        reasons=reasons or ["No critical resources required for this priority"],
        confidence=confidence,
        status="PROPOSED",
    )
