from dataclasses import dataclass, field

CRITICAL_SYMPTOM_KEYWORDS = {
    "chest pain": 20,
    "difficulty breathing": 22,
    "shortness of breath": 18,
    "unconscious": 30,
    "unresponsive": 30,
    "severe bleeding": 22,
    "seizure": 20,
    "stroke symptoms": 25,
}


@dataclass
class AgentDecisionResult:
    agent_type: str
    input_snapshot: dict
    proposed_action: dict
    reasons: list[str] = field(default_factory=list)
    confidence: float = 0.5
    status: str = "PROPOSED"


def run_triage_agent(patient: dict) -> AgentDecisionResult:
    """Dataset-aware Triage Agent.
    Uses whatever clinically relevant features are actually present in the dataset.
    Does not assume all vitals exist.
    """
    reasons: list[str] = []
    score = 0.0
    features_used = 0

    spo2 = patient.get("spo2")
    if spo2 is not None:
        features_used += 1
        if spo2 < 90:
            score += 40
            reasons.append(f"SpO2 critically low ({spo2}%) -> +40")
        elif spo2 < 94:
            score += 20
            reasons.append(f"SpO2 below normal ({spo2}%) -> +20")

    hr = patient.get("heart_rate")
    if hr is not None:
        features_used += 1
        if hr > 130 or hr < 45:
            score += 20
            reasons.append(f"Heart rate severely abnormal ({hr} bpm) -> +20")
        elif hr > 110 or hr < 55:
            score += 10
            reasons.append(f"Heart rate moderately abnormal ({hr} bpm) -> +10")

    sbp = patient.get("systolic_bp")
    if sbp is not None:
        features_used += 1
        if sbp < 90 or sbp > 180:
            score += 15
            reasons.append(f"Systolic BP abnormal ({sbp} mmHg) -> +15")

    temp = patient.get("temperature")
    if temp is not None:
        features_used += 1
        if temp >= 39.5 or temp <= 35.0:
            score += 10
            reasons.append(f"Temperature abnormal ({temp}C) -> +10")

    age = patient.get("age")
    if age is not None and isinstance(age, (int, float)):
        features_used += 1
        if age >= 65 or age <= 5:
            score += 10
            reasons.append(f"Age risk factor ({age} yrs) -> +10")

    if patient.get("emergency_status"):
        features_used += 1
        score += 15
        reasons.append("Flagged as emergency arrival -> +15")

    symptoms = patient.get("symptoms", [])
    if symptoms:
        features_used += 1
        matched_points = 0
        if isinstance(symptoms, str):
            symptoms = [symptoms]
        for symptom in symptoms:
            sym_lower = str(symptom).lower()
            for keyword, points in CRITICAL_SYMPTOM_KEYWORDS.items():
                if keyword in sym_lower:
                    matched_points += points
                    reasons.append(f"Critical symptom '{keyword}' -> +{points}")
        score += min(matched_points, 40)

    score = min(score, 100.0)

    if score >= 70:
        priority = "P1"
    elif score >= 45:
        priority = "P2"
    elif score >= 20:
        priority = "P3"
    else:
        priority = "P4"

    confidence = round(min(0.5 + (score / 200) + (0.05 * len(reasons)), 0.99), 3)

    return AgentDecisionResult(
        agent_type="TRIAGE",
        input_snapshot={k: v for k, v in patient.items() if k != "id"},
        proposed_action={
            "severity_score": round(score, 1),
            "priority": priority,
            "features_used_count": features_used,
            "label": "Research prototype scoring - transparent feature contribution",
        },
        reasons=reasons or ["No abnormal signals detected from available dataset features"],
        confidence=confidence,
    )
