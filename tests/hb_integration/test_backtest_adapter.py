import pandas as pd
import pytest
from hummingbot_chan.hb_integration.backtest_adapter import (
    BacktestAdapter,
    BacktestResult,
)


def test_backtest_adapter_stores_symbol_and_timeframe():
    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h")
    assert adapter.symbol == "BTC-USDT"
    assert adapter.timeframe == "1h"


def test_backtest_adapter_load_fixture():
    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h")
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    adapter.load_fixture(df)
    assert adapter.data is not None
    assert adapter.data_length == 100


def test_backtest_adapter_iterate_bars():
    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h", min_bars=10)
    df = pd.DataFrame(
        {
            "close": list(range(100, 110)),
            "high": list(range(100, 110)),
            "low": list(range(100, 110)),
            "volume": [10] * 10,
        }
    )
    adapter.load_fixture(df)

    bars = list(adapter.iterate_bars(start_idx=10))
    assert len(bars) == 0


def test_backtest_adapter_run_backtest():
    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h", min_bars=10)
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    adapter.load_fixture(df)

    result = adapter.run_backtest(start_idx=10, end_idx=50)
    assert isinstance(result, BacktestResult)
    assert result.bars_processed > 0
    assert result.signals_emitted >= 0


def test_backtest_result_dataclass():
    result = BacktestResult(
        bars_processed=100,
        signals_emitted=5,
        first_signal="LONG",
        last_signal="SHORT",
    )
    assert result.bars_processed == 100
    assert result.signals_emitted == 5
    assert result.first_signal == "LONG"
    assert result.last_signal == "SHORT"


def test_backtest_adapter_no_data_raises():
    adapter = BacktestAdapter(symbol="BTC-USDT")
    with pytest.raises(ValueError):
        list(adapter.iterate_bars())


def test_backtest_adapter_min_bars():
    adapter = BacktestAdapter(symbol="BTC-USDT", min_bars=30)
    assert adapter.min_bars == 30
    assert adapter.strategy.min_bars == 30
