from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig


def test_strategy_initialization():
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )
    strategy = ChanPerpStrategy(config=config)
    assert strategy.config.symbol == "BTC-USDT"
    assert strategy.config.leverage == 3
