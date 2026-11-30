from dataclasses import dataclass, field


@dataclass
class AgentDecisionResult:
    agent_type: str
    input_snapshot: dict
    proposed_action: dict
    reasons: list[str] = field(default_factory=list)
    confidence: float = 0.0
    status: str = "PROPOSED"
