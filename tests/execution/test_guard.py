from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig
from hummingbot_chan.decision.action_types import ActionType


def test_execution_guard_allows_first_action():
    config = GuardConfig(min_action_interval_seconds=1)
    guard = ExecutionGuard(config=config)
    allowed, reason = guard.can_execute(ActionType.OPEN_LONG)
    assert allowed is True
    assert reason is None


def test_execution_guard_blocks_during_cooldown():
    config = GuardConfig(min_action_interval_seconds=60)
    guard = ExecutionGuard(config=config)
    guard.record_action()
    allowed, reason = guard.can_execute(ActionType.OPEN_LONG)
    assert allowed is False
    assert "cooldown" in reason.lower()


def test_execution_guard_allows_after_cooldown():
    import time

    config = GuardConfig(min_action_interval_seconds=0)
    guard = ExecutionGuard(config=config)
    guard.record_action()
    time.sleep(0.01)
    allowed, reason = guard.can_execute(ActionType.OPEN_LONG)
    assert allowed is True
