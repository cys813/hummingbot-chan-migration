from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.execution.order_policy import OrderPolicy
from hummingbot_chan.execution.result import ExecutionResult
from hummingbot_chan.decision.action_types import ActionType


def test_executor_maps_open_long_to_buy():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order(ActionType.OPEN_LONG, size=1.0, price=50000.0)
    assert intent["side"] == "BUY"
    assert intent["type"] == "MARKET"
    assert intent["amount"] == 1.0


def test_executor_maps_open_short_to_sell():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order(ActionType.OPEN_SHORT, size=1.0, price=50000.0)
    assert intent["side"] == "SELL"
    assert intent["type"] == "MARKET"


def test_executor_close_long_sets_reduce_only():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order(ActionType.CLOSE_LONG, size=1.0, price=50000.0)
    assert intent["reduce_only"] is True


def test_executor_close_short_sets_reduce_only():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order(ActionType.CLOSE_SHORT, size=1.0, price=50000.0)
    assert intent["reduce_only"] is True


def test_executor_returns_execution_result():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    result = executor.submit(ActionType.OPEN_LONG, size=1.0)
    assert isinstance(result, ExecutionResult)
    assert result.submitted is False
    assert "No adapter configured" in result.error
