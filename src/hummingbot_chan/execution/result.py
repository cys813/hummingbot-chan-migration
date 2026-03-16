from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class ExecutionResult:
    submitted: bool
    order_intent: Optional[Dict[str, Any]]
    exchange_order_id: Optional[str] = None
    error: Optional[str] = None
