from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig
from hummingbot_chan.decision.action_types import ActionType


def test_risk_manager_allows_action_under_limits():
    config = RiskConfig(max_position_size=10.0, leverage_limit=5)
    manager = RiskManager(config=config)
    allowed, reason = manager.can_execute(ActionType.OPEN_LONG, 1.0, 3)
    assert allowed is True
    assert reason is None


def test_risk_manager_rejects_exceeding_position_size():
    config = RiskConfig(max_position_size=5.0, leverage_limit=5)
    manager = RiskManager(config=config)
    allowed, reason = manager.can_execute(ActionType.OPEN_LONG, 10.0, 3)
    assert allowed is False
    assert "position size" in reason.lower()


def test_risk_manager_rejects_exceeding_leverage():
    config = RiskConfig(max_position_size=10.0, leverage_limit=5)
    manager = RiskManager(config=config)
    allowed, reason = manager.can_execute(ActionType.OPEN_LONG, 1.0, 10)
    assert allowed is False
    assert "leverage" in reason.lower()
