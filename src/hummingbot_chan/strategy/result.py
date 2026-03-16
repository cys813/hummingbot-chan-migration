from dataclasses import dataclass
from typing import Optional, Dict, Any
from hummingbot_chan.decision.action_types import ActionType


@dataclass
class EvaluationResult:
    action: ActionType
    guard_passed: bool
    guard_reason: Optional[str]
    risk_passed: bool
    risk_reason: Optional[str]
    order_intent: Optional[Dict[str, Any]]
    decision_reason: str
