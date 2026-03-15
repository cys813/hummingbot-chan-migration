from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig


def test_risk_manager_allows_action_under_limits():
    config = RiskConfig(
        max_position_size=10.0, leverage_limit=5, min_action_interval_seconds=1
    )
    manager = RiskManager(config=config)
    # No previous action recorded, so no cooldown
    allowed, reason = manager.can_execute("OPEN_LONG", 1.0, 3)
    assert allowed is True
    assert reason is None


def test_risk_manager_rejects_exceeding_position_size():
    config = RiskConfig(
        max_position_size=5.0, leverage_limit=5, min_action_interval_seconds=1
    )
    manager = RiskManager(config=config)
    # No previous action recorded, so no cooldown, but size exceeds limit
    allowed, reason = manager.can_execute("OPEN_LONG", 10.0, 3)
    assert allowed is False
    assert "position size" in reason.lower()


def test_risk_manager_rejects_cooldown_active():
    config = RiskConfig(
        max_position_size=10.0, leverage_limit=5, min_action_interval_seconds=60
    )
    manager = RiskManager(config=config)
    manager.record_last_action()
    allowed, reason = manager.can_execute("OPEN_LONG", 1.0, 3)
    assert allowed is False
    assert "cooldown" in reason.lower()
