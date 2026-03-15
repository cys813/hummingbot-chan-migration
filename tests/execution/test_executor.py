from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.execution.order_policy import OrderPolicy


def test_executor_maps_open_long_to_buy():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order("OPEN_LONG", size=1.0, price=50000.0)
    assert intent["side"] == "BUY"
    assert intent["type"] == "MARKET"
    assert intent["amount"] == 1.0


def test_executor_maps_open_short_to_sell():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order("OPEN_SHORT", size=1.0, price=50000.0)
    assert intent["side"] == "SELL"
    assert intent["type"] == "MARKET"


def test_executor_close_position_sets_reduce_only():
    policy = OrderPolicy(symbol="BTC-USDT", connector_name="binance_perpetual")
    executor = Executor(policy=policy)
    intent = executor.prepare_order(
        "CLOSE_POSITION", size=1.0, price=50000.0, is_close=True
    )
    assert intent["reduce_only"] is True
