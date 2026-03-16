from hummingbot_chan.strategy.runtime_binding import RuntimeBinding
from hummingbot_chan.strategy.mode import TradingMode


def test_runtime_binding_keeps_mode_and_symbol():
    binding = RuntimeBinding(symbol="BTC-USDT", mode=TradingMode.PAPER)
    assert binding.symbol == "BTC-USDT"
    assert binding.mode == TradingMode.PAPER
