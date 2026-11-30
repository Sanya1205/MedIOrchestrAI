def analyze_dataset_capabilities(mappings: list[dict]) -> dict:
    mapped_fields = {m["normalized_field"] for m in mappings if m.get("normalized_field")}

    # 1. TRIAGE AGENT
    has_vitals = any(f in mapped_fields for f in ["spo2", "heart_rate", "systolic_bp", "temperature"])
    has_patient_basic = any(f in mapped_fields for f in ["patient_id", "age", "gender", "emergency_status", "severity", "symptoms"])

    if has_vitals and has_patient_basic:
        triage_status = "FULLY_SUPPORTED"
        triage_reason = "Vitals, age, and clinical features detected."
    elif has_patient_basic:
        triage_status = "PARTIALLY_SUPPORTED"
        triage_reason = "Basic patient demographics/emergency flags detected without full vital signs."
    else:
        triage_status = "UNAVAILABLE"
        triage_reason = "No patient vitals or demographic fields detected."

    # 2. BED ALLOCATION AGENT
    has_explicit_beds = any(f in mapped_fields for f in ["bed_id", "bed_code", "bed_type", "bed_status"])
    has_bed_dept = "department" in mapped_fields or "ward" in mapped_fields or "bed_department" in mapped_fields

    if has_explicit_beds:
        bed_status = "FULLY_SUPPORTED"
        bed_reason = "Bed capacity, bed codes, and department information detected."
    elif has_bed_dept:
        bed_status = "PARTIALLY_SUPPORTED"
        bed_reason = "Department/ward information detected; bed capacity can be inferred or simulated."
    else:
        bed_status = "UNAVAILABLE"
        bed_reason = "No bed-capacity or department information detected."

    # 3. DOCTOR SCHEDULING AGENT
    has_doc_info = any(f in mapped_fields for f in ["doctor_id", "doctor_name", "specialty"])
    has_doc_workload = any(f in mapped_fields for f in ["doctor_workload", "doctor_max_workload", "doctor_availability"])

    if has_doc_info and has_doc_workload:
        doc_status = "FULLY_SUPPORTED"
        doc_reason = "Doctor profiles, specialties, and workload capacity fields detected."
    elif has_doc_info:
        doc_status = "PARTIALLY_SUPPORTED"
        doc_reason = "Doctor records detected; dynamic scheduling available with default capacity."
    else:
        doc_status = "UNAVAILABLE"
        doc_reason = "No physician or staff scheduling fields detected."

    # 4. RESOURCE MANAGEMENT AGENT
    has_res_type = "resource_type" in mapped_fields or "resource_id" in mapped_fields
    has_res_qty = any(f in mapped_fields for f in ["total_quantity", "available_quantity", "consumed_quantity"])

    if has_res_type and has_res_qty:
        res_status = "FULLY_SUPPORTED"
        res_reason = "Resource inventory items and quantity tracking detected."
    elif has_res_type:
        res_status = "PARTIALLY_SUPPORTED"
        res_reason = "Resource items detected without explicit stock quantities."
    else:
        res_status = "UNAVAILABLE"
        res_reason = "No medical resource or inventory fields detected."

    # Count active agents for Coordinator
    active_agent_count = sum(1 for s in [triage_status, bed_status, doc_status, res_status] if s in ("FULLY_SUPPORTED", "PARTIALLY_SUPPORTED"))

    if active_agent_count >= 3:
        coord_status = "FULLY_SUPPORTED"
        coord_reason = f"Multi-agent coordination active for {active_agent_count} supported agents."
    elif active_agent_count >= 1:
        coord_status = "PARTIALLY_SUPPORTED"
        coord_reason = f"Partial coordination active for {active_agent_count} available agent(s)."
    else:
        coord_status = "UNAVAILABLE"
        coord_reason = "No individual agents available for multi-agent coordination."

    # 5. REINFORCEMENT LEARNING SIMULATION
    has_time = any(f in mapped_fields for f in ["arrival_time", "event_timestamp"])
    if has_time and active_agent_count >= 2:
        rl_status = "FULLY_SUPPORTED"
        rl_reason = "Temporal sequence data and multi-agent state space available for RL training."
    elif active_agent_count >= 1:
        rl_status = "PARTIALLY_SUPPORTED"
        rl_reason = "Static state space available; RL can execute over synthetic environment simulation."
    else:
        rl_status = "UNAVAILABLE"
        rl_reason = "Insufficient state and action information detected."

    # 6. EXPLAINABILITY (XAI)
    xai_status = "FULLY_SUPPORTED"
    xai_reason = "Rule-based factor importance and natural language decision summaries available."

    return {
        "capabilities": {
            "triage": {"status": triage_status, "reason": triage_reason},
            "bed_allocation": {"status": bed_status, "reason": bed_reason},
            "doctor_scheduling": {"status": doc_status, "reason": doc_reason},
            "resource_management": {"status": res_status, "reason": res_reason},
            "coordinator": {"status": coord_status, "reason": coord_reason},
            "rl_simulation": {"status": rl_status, "reason": rl_reason},
            "explainability": {"status": xai_status, "reason": xai_reason},
        },
        "active_agents_count": active_agent_count,
        "total_mapped_fields": len(mapped_fields),
    }
