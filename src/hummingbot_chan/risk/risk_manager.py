import time
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class RiskConfig:
    max_position_size: float
    leverage_limit: int
    min_action_interval_seconds: int = 1


class RiskManager:
    """
    Enforces phase-1 risk controls: position cap, leverage bound, action cooldown.
    Can reject execution even when resolver approves an action.
    """

    def __init__(self, config: RiskConfig):
        self.config = config
        self._last_action_time: Optional[float] = None

    def can_execute(
        self, action: str, size: float, leverage: int
    ) -> Tuple[bool, Optional[str]]:
        now = time.time()

        # Cooldown check
        if self._last_action_time is not None:
            elapsed = now - self._last_action_time
            if elapsed < self.config.min_action_interval_seconds:
                return (
                    False,
                    f"cooldown active: {self.config.min_action_interval_seconds - elapsed:.1f}s remaining",
                )

        # Position size check (only for opens)
        if action.startswith("OPEN_"):
            if size > self.config.max_position_size:
                return (
                    False,
                    f"position size {size} exceeds max {self.config.max_position_size}",
                )

        # Leverage check (only for positions)
        if "OPEN" in action or "CLOSE" in action:
            if leverage > self.config.leverage_limit:
                return (
                    False,
                    f"leverage {leverage} exceeds limit {self.config.leverage_limit}",
                )

        return True, None

    def record_last_action(self):
        self._last_action_time = time.time()
