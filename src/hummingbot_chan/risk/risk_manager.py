from dataclasses import dataclass
from typing import Optional, Tuple
from hummingbot_chan.decision.action_types import ActionType


@dataclass
class RiskConfig:
    max_position_size: float
    leverage_limit: int


class RiskManager:
    def __init__(self, config: RiskConfig):
        self.config = config

    def can_execute(
        self, action: ActionType, size: float, leverage: int
    ) -> Tuple[bool, Optional[str]]:
        if action.is_open():
            if size > self.config.max_position_size:
                return (
                    False,
                    f"position size {size} exceeds max {self.config.max_position_size}",
                )

        if action in (
            ActionType.OPEN_LONG,
            ActionType.OPEN_SHORT,
            ActionType.CLOSE_LONG,
            ActionType.CLOSE_SHORT,
        ):
            if leverage > self.config.leverage_limit:
                return (
                    False,
                    f"leverage {leverage} exceeds limit {self.config.leverage_limit}",
                )

        return True, None
