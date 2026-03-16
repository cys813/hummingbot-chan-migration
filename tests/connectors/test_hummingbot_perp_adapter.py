from hummingbot_chan.connectors.hummingbot_perp_adapter import HummingbotPerpAdapter


class DummyConnector:
    pass


def test_hummingbot_perp_adapter_wraps_connector_instance():
    adapter = HummingbotPerpAdapter(connector=DummyConnector(), symbol="BTC-USDT")
    assert adapter.symbol == "BTC-USDT"
