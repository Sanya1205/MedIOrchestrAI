from apps.agents.triage import AgentDecisionResult


def run_coordinator_agent(
    patient: dict,
    priority: str,
    agent_results: dict[str, AgentDecisionResult],
) -> AgentDecisionResult:
    """Coordinator Agent that dynamically coordinates active/supported agents."""
    active_agents = [atype for atype, res in agent_results.items() if res.status != "UNAVAILABLE"]
    reasons = [f"Coordinated proposal combining output from {len(active_agents)} active agents ({', '.join(active_agents)})"]

    confidences = [res.confidence for res in agent_results.values() if res.status != "UNAVAILABLE"]
    avg_conf = round(sum(confidences) / max(len(confidences), 1), 3)

    final_plan = {
        "priority": priority,
        "active_agents": active_agents,
        "bed_id": agent_results.get("BED", AgentDecisionResult("BED", {}, {})).proposed_action.get("bed_id"),
        "doctor_id": agent_results.get("DOCTOR", AgentDecisionResult("DOCTOR", {}, {})).proposed_action.get("doctor_id"),
        "resource_reservations": agent_results.get("RESOURCE", AgentDecisionResult("RESOURCE", {}, {})).proposed_action.get("reservations", []),
        "shortages": agent_results.get("RESOURCE", AgentDecisionResult("RESOURCE", {}, {})).proposed_action.get("shortages", []),
    }

    return AgentDecisionResult(
        agent_type="COORDINATOR",
        input_snapshot={"priority": priority, "active_agents": active_agents},
        proposed_action=final_plan,
        reasons=reasons,
        confidence=avg_conf,
        status="APPROVED",
    )
