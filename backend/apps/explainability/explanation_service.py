import re

CONTRIBUTION_PATTERN = re.compile(r"^(?P<label>.+?)\s*->\s*\+(?P<points>\d+(?:\.\d+)?)$")


def _parse_triage_reasons(reasons: list[str]) -> list[dict]:
    contributions = []
    for reason in reasons:
        match = CONTRIBUTION_PATTERN.match(reason.strip())
        if match:
            contributions.append({
                "factor": match.group("label"),
                "contribution": float(match.group("points")),
                "direction": "increases_severity",
            })
    return contributions


def generate_explanation(agent_type: str, reasons: list[str], confidence: float, proposed_action: dict) -> dict:
    if agent_type == "TRIAGE":
        contributions = _parse_triage_reasons(reasons)
        total = sum(c["contribution"] for c in contributions)
        if contributions:
            top = max(contributions, key=lambda c: c["contribution"])
            summary = (
                f"Severity score {proposed_action.get('severity_score', '?')}/100 "
                f"({proposed_action.get('priority', '?')}) driven mainly by: {top['factor']}. "
                f"{len(contributions)} factor(s) contributed +{total:.0f} points. "
                f"Confidence {confidence * 100:.0f}%."
            )
        else:
            summary = f"No abnormal signals detected. Confidence {confidence * 100:.0f}%."
        return {
            "method": "RULE_BASED_FACTORS",
            "feature_contributions": contributions,
            "natural_language_summary": summary,
            "model_version": "triage-prototype-v1",
        }

    reason_text = "; ".join(reasons) if reasons else "No reasons recorded"
    summary = f"{agent_type.title()} agent decision ({confidence * 100:.0f}% confidence): {reason_text}"
    return {
        "method": "RULE_BASED_FACTORS",
        "feature_contributions": [],
        "natural_language_summary": summary,
        "model_version": "prototype-v1",
    }
