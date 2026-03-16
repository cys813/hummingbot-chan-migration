from hummingbot_chan.signal_engine.contract import ChanSignalContract


def test_chan_signal_contract_requires_version_and_symbol():
    payload = ChanSignalContract(
        version="1",
        signal_id="abc",
        symbol="BTC-USDT",
        signal="LONG",
        timestamp=1,
        source="chan",
    )
    assert payload.version == "1"
    assert payload.symbol == "BTC-USDT"
