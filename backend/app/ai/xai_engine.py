"""XAI (Explainable AI) engine.

Mode A - implemented here - builds feature-contribution explanations
directly from the deterministic scoring logic already used by the agents.
Every triage decision's `reasons` list is written in a strict
"<description> -> +<points>" format specifically so it can be parsed back
into a structured, auditable feature-contribution breakdown without
inventing any numbers.

Mode B (SHAP/LIME) is intentionally NOT implemented: this project has no
trained ML model to explain, and the project's own guidance is explicit
that fabricated SHAP values are worse than no explanation at all. If a
trained model is introduced later, a `SHAP_KERNEL` method can be added
alongside this one without changing the schema.
"""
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
    """Returns a dict matching the XAIExplanation model's explainable fields.
    Never returns fabricated per-feature weights for agent types whose
    reasons aren't already structured as scored contributions (BED, DOCTOR,
    RESOURCE, COORDINATOR) - their `feature_contributions` list is simply
    empty, and the natural-language summary is built from their real
    reasons instead. Showing nothing is more honest than showing invented
    numbers.
    """
    if agent_type == "TRIAGE":
        contributions = _parse_triage_reasons(reasons)
        total = sum(c["contribution"] for c in contributions)
        if contributions:
            top = max(contributions, key=lambda c: c["contribution"])
            summary = (
                f"Severity score {proposed_action.get('severity_score', '?')}/100 "
                f"({proposed_action.get('priority', '?')}) driven mainly by: {top['factor']}. "
                f"{len(contributions)} factor(s) contributed a combined +{total:.0f} points. "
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

    # Non-triage agents: still a real, auditable explanation - just prose
    # over the agent's actual reasons rather than a numeric factor
    # breakdown, since those reasons aren't expressed as scored deltas.
    reason_text = "; ".join(reasons) if reasons else "No reasons recorded"
    summary = f"{agent_type.title()} agent decision ({confidence * 100:.0f}% confidence): {reason_text}"
    return {
        "method": "RULE_BASED_FACTORS",
        "feature_contributions": [],
        "natural_language_summary": summary,
        "model_version": "prototype-v1",
    }
