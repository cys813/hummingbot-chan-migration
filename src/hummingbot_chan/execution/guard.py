"""ExecutionGuard with support for injection of time source (for backtesting)."""

import time
from dataclasses import dataclass
from typing import Optional, Tuple, Callable


@dataclass
class GuardConfig:
    min_action_interval_seconds: int = 1


class ExecutionGuard:
    """Guard to prevent actions from being executed too frequently.

    支持两种时间源：
    1. 默认使用 time.time() (实时模式)
    2. backtesting 可注入 get_time_func 来使用模拟时间
    """

    def __init__(self, config: GuardConfig, get_time_func: Optional[Callable[[], float]] = None):
        self.config = config
        self._last_action_time: Optional[float] = None
        self._get_time = get_time_func or time.time

    def can_execute(self, action) -> Tuple[bool, Optional[str]]:
        now = self._get_time()
        if self._last_action_time is not None:
            elapsed = now - self._last_action_time
            if elapsed < self.config.min_action_interval_seconds:
                return (
                    False,
                    f"cooldown active: {self.config.min_action_interval_seconds - elapsed:.1f}s remaining",
                )
        return True, None

    def record_action(self):
        self._last_action_time = self._get_time()
