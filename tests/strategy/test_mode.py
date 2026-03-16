from hummingbot_chan.strategy.mode import TradingMode


def test_trading_mode_contains_simulated_paper_live():
    assert TradingMode.SIMULATED.value == "SIMULATED"
    assert TradingMode.PAPER.value == "PAPER"
    assert TradingMode.LIVE.value == "LIVE"
