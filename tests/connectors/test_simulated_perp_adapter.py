from hummingbot_chan.connectors.simulated_perp_adapter import SimulatedPerpAdapter


def test_submit_order_creates_in_flight_order():
    adapter = SimulatedPerpAdapter(symbol="BTC-USDT")
    order = adapter.submit_order(symbol="BTC-USDT", side="BUY", amount=1.0)

    assert order.order_id is not None
    assert order.status in {"PENDING_SUBMIT", "OPEN"}


def test_simulated_adapter_tracks_position():
    adapter = SimulatedPerpAdapter(
        symbol="BTC-USDT", initial_side="LONG", initial_size=1.0
    )
    position = adapter.fetch_position()

    assert position.symbol == "BTC-USDT"
    assert position.side == "LONG"
    assert position.size == 1.0


def test_simulated_adapter_can_fill_order():
    adapter = SimulatedPerpAdapter(symbol="BTC-USDT")
    order = adapter.submit_order(symbol="BTC-USDT", side="BUY", amount=1.0)

    adapter.simulate_fill(order.order_id)
    filled = adapter.fetch_order(order.order_id)

    assert filled.status == "FILLED"
