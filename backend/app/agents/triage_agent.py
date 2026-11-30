from app.agents.base_agent import AgentDecisionResult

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


def run_triage_agent(patient: dict) -> AgentDecisionResult:
    """Transparent, rule-based prototype triage scorer.

    IMPORTANT: This is a research prototype scoring function, not a validated
    clinical triage tool. Every contribution to the score is returned as a
    human-readable reason so it can be audited (and later fed into the XAI
    engine without inventing numbers).
    """
    reasons: list[str] = []
    score = 0.0

    spo2 = patient["spo2"]
    if spo2 < 90:
        score += 40
        reasons.append(f"SpO2 critically low ({spo2}%) -> +40")
    elif spo2 < 94:
        score += 20
        reasons.append(f"SpO2 below normal ({spo2}%) -> +20")

    hr = patient["heart_rate"]
    if hr > 130 or hr < 45:
        score += 20
        reasons.append(f"Heart rate severely abnormal ({hr} bpm) -> +20")
    elif hr > 110 or hr < 55:
        score += 10
        reasons.append(f"Heart rate moderately abnormal ({hr} bpm) -> +10")

    sbp = patient["systolic_bp"]
    if sbp < 90 or sbp > 180:
        score += 15
        reasons.append(f"Systolic BP abnormal ({sbp} mmHg) -> +15")

    temp = patient["temperature"]
    if temp >= 39.5 or temp <= 35.0:
        score += 10
        reasons.append(f"Temperature abnormal ({temp}C) -> +10")

    age = patient["age"]
    if age >= 65 or age <= 5:
        score += 10
        reasons.append(f"Age risk factor ({age} yrs) -> +10")

    if patient.get("emergency_status"):
        score += 15
        reasons.append("Flagged as emergency arrival -> +15")

    symptoms = [s.lower() for s in patient.get("symptoms", [])]
    matched_points = 0
    for symptom in symptoms:
        for keyword, points in CRITICAL_SYMPTOM_KEYWORDS.items():
            if keyword in symptom:
                matched_points += points
                reasons.append(f"Critical symptom '{keyword}' -> +{points}")
    score += min(matched_points, 40)  # cap symptom contribution

    score = min(score, 100.0)

    if score >= 70:
        priority = "P1"
    elif score >= 45:
        priority = "P2"
    elif score >= 20:
        priority = "P3"
    else:
        priority = "P4"

    # Deterministic, transparent confidence: more extreme / more corroborating
    # signals -> higher confidence. Explicitly not a calibrated probability.
    confidence = round(min(0.5 + (score / 200) + (0.05 * len(reasons)), 0.99), 3)

    return AgentDecisionResult(
        agent_type="TRIAGE",
        input_snapshot=patient,
        proposed_action={
            "severity_score": round(score, 1),
            "priority": priority,
            "label": "Research prototype scoring - not a validated clinical triage tool",
        },
        reasons=reasons or ["No abnormal signals detected"],
        confidence=confidence,
    )
