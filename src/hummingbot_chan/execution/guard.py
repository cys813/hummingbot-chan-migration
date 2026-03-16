import time
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class GuardConfig:
    min_action_interval_seconds: int = 1


class ExecutionGuard:
    def __init__(self, config: GuardConfig):
        self.config = config
        self._last_action_time: Optional[float] = None

    def can_execute(self, action) -> Tuple[bool, Optional[str]]:
        now = time.time()
        if self._last_action_time is not None:
            elapsed = now - self._last_action_time
            if elapsed < self.config.min_action_interval_seconds:
                return (
                    False,
                    f"cooldown active: {self.config.min_action_interval_seconds - elapsed:.1f}s remaining",
                )
        return True, None

    def record_action(self):
        self._last_action_time = time.time()
