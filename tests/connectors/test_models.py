from hummingbot_chan.connectors.models import (
    ConnectorStatus,
    ExchangePosition,
    ExchangeOrder,
)


def test_exchange_position_defaults():
    position = ExchangePosition(symbol="BTC-USDT")
    assert position.symbol == "BTC-USDT"
    assert position.side == "FLAT"
    assert position.size == 0.0
    assert position.is_synced is False
