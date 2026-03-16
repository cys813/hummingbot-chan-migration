from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter


def test_mock_adapter_returns_default_position():
    adapter = MockPerpAdapter(symbol="BTC-USDT")
    position = adapter.fetch_position()
    assert position.symbol == "BTC-USDT"
    assert position.side == "FLAT"
