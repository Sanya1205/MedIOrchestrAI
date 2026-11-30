SCENARIOS = {
    "NORMAL_FLOW": {
        "code": "NORMAL_FLOW",
        "name": "Normal Hospital Flow",
        "description": "Baseline hospital conditions with standard patient arrival rates and normal resource utilization.",
        "surge_multiplier": 1.0,
        "resource_reduction": 0.0,
    },
    "EMERGENCY_SURGE": {
        "code": "EMERGENCY_SURGE",
        "name": "Emergency Patient Surge",
        "description": "Sudden 300% increase in emergency arrivals (P1/P2 priority) testing triage and bed reallocation capacity.",
        "surge_multiplier": 3.0,
        "resource_reduction": 0.1,
    },
    "RESOURCE_SHORTAGE": {
        "code": "RESOURCE_SHORTAGE",
        "name": "Critical Resource Shortage",
        "description": "Oxygen and ventilator availability reduced by 60% testing priority allocation and safety interventions.",
        "surge_multiplier": 1.2,
        "resource_reduction": 0.6,
    },
    "STAFF_SHORTAGE": {
        "code": "STAFF_SHORTAGE",
        "name": "Physician & Nurse Staff Shortage",
        "description": "50% reduction in active doctor shift availability testing scheduling re-allocation.",
        "surge_multiplier": 1.1,
        "resource_reduction": 0.5,
    },
    "ICU_SHORTAGE": {
        "code": "ICU_SHORTAGE",
        "name": "ICU Bed Contention Crisis",
        "description": "ICU capacity capped at 0 available beds testing conflict resolution and escalation.",
        "surge_multiplier": 1.5,
        "resource_reduction": 0.8,
    },
    "COMBINED_CRISIS": {
        "code": "COMBINED_CRISIS",
        "name": "Combined Multi-System Crisis",
        "description": "Simultaneous emergency surge, ICU saturation, and ventilator depletion testing full multi-agent coordination.",
        "surge_multiplier": 2.5,
        "resource_reduction": 0.7,
    },
}
