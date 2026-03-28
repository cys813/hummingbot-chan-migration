"""Tests for execution guard with time injection (backtesting compatibility)."""

import time
from unittest.mock import Mock
from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig


def test_guard_uses_injected_time_source():
    """Test that ExecutionGuard uses the injected get_time_func, not time.time()."""
    # Create a mock time function
    mock_time = Mock(side_effect=[100.0, 100.1, 100.2])
    config = GuardConfig(min_action_interval_seconds=1)
    guard = ExecutionGuard(config=config, get_time_func=mock_time)

    # First action should be allowed
    allowed, reason = guard.can_execute("OPEN_LONG")
    assert allowed is True
    assert reason is None
    guard.record_action()

    # Second action immediately should be blocked (using mock time, still within 1s)
    allowed, reason = guard.can_execute("OPEN_LONG")
    assert allowed is False
    assert "cooldown" in reason.lower()

    # Verify mock_time was called, not time.time()
    mock_time.assert_called()


def test_guard_injected_time_advances():
    """Test that guard cooldown respects injected time advancement."""
    call_times = [100.0, 101.5]  # 1.5 seconds apart
    mock_time = Mock(side_effect=call_times)
    config = GuardConfig(min_action_interval_seconds=1)
    guard = ExecutionGuard(config=config, get_time_func=mock_time)

    guard.record_action()  # at t=100.0

    # After 1.5 seconds (t=101.5), should be allowed
    allowed, reason = guard.can_execute("OPEN_LONG")
    assert allowed is True
    assert reason is None


def test_guard_initial_state_with_injected_time():
    """Test initial state when using injected time."""
    mock_time = Mock(return_value=200.0)
    config = GuardConfig(min_action_interval_seconds=2)
    guard = ExecutionGuard(config=config, get_time_func=mock_time)

    # No action recorded yet, should allow regardless of time
    allowed, reason = guard.can_execute("OPEN_LONG")
    assert allowed is True
    assert reason is None


def test_guard_multiple_actions_with_injected_time():
    """Test that guard accepts time from injected function and respects cooldown."""
    call_count = {'count': 0}
    # Give us enough time values for all calls in the test
    base_time = 1000.0
    
    def get_time_func():
        t = base_time + call_count['count']
        call_count['count'] += 1
        return t
    
    mock_time = Mock(side_effect=get_time_func)
    config = GuardConfig(min_action_interval_seconds=2)
    guard = ExecutionGuard(config=config, get_time_func=mock_time)

    # Action 1 at t=1000.0
    allowed, _ = guard.can_execute("OPEN_LONG")
    assert allowed
    guard.record_action()

    # Action 2 at t=1001.0 - blocked (only 1s elapsed)
    allowed, _ = guard.can_execute("OPEN_SHORT")
    assert not allowed
    assert "cooldown" in _.lower()

    # Action 3 at t=1002.0 - allowed (2s elapsed from action 1)
    allowed, _ = guard.can_execute("CLOSE_LONG")
    assert allowed
    guard.record_action()