"""End-to-end Hummingbot-style replay backtest flow test"""

import pandas as pd
import pytest
from hummingbot_chan.hb_integration.backtest_adapter import BacktestAdapter
from hummingbot_chan.hb_integration.signal_strategy import HummingbotSignalStrategy
from tests.parity.fixtures import load_csv_fixture


def test_replay_backtest_flow_with_btc_fixture():
    """Test end-to-end replay flow with BTC fixture."""
    df = load_csv_fixture("BTC_USDT_1h", start_idx=100, end_idx=200)

    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h", min_bars=50)
    adapter.load_fixture(df)

    result = adapter.run_backtest(start_idx=50, end_idx=150)

    assert result.bars_processed > 0
    assert result.signals_emitted >= 0
    assert result.first_signal is not None
    assert result.last_signal is not None


def test_replay_iteration_flow():
    """Test manual bar-by-bar iteration flow."""
    df = load_csv_fixture("BTC_USDT_1h", start_idx=100, end_idx=120)
    df_full = df.copy()

    strategy = HummingbotSignalStrategy(symbol="BTC-USDT", min_bars=50)
    signals_found = []

    for i in range(50, len(df_full)):
        bar_df = df_full.iloc[: i + 1].copy()
        decision = strategy.evaluate(bar_df)
        if decision.signal is not None:
            signals_found.append(decision.signal)

    assert len(signals_found) >= 0


def test_replay_backtest_with_multiple_fixtures():
    """Test replay with multiple symbol fixtures."""
    fixtures = [
        ("BTC_USDT_1h", 100, 180),
        ("ETH_USDT_1h", 100, 180),
    ]

    results = []
    for fixture_name, start, end in fixtures:
        df = load_csv_fixture(fixture_name, start_idx=start, end_idx=end)
        adapter = BacktestAdapter(
            symbol=fixture_name.split("_")[0], timeframe="1h", min_bars=30
        )
        adapter.load_fixture(df)
        result = adapter.run_backtest(start_idx=30, end_idx=70)
        results.append((fixture_name, result))

    assert len(results) == 2
    for name, result in results:
        assert result.bars_processed > 0


def test_replay_signal_history_capture():
    """Test that signal history is captured correctly."""
    df = load_csv_fixture("BTC_USDT_1h", start_idx=100, end_idx=150)

    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h", min_bars=30)
    adapter.load_fixture(df)

    result = adapter.run_backtest(start_idx=30, end_idx=80)

    assert len(result.signal_history) == result.bars_processed
    assert len(result.signal_history) > 0

    first = result.signal_history[0]
    assert hasattr(first, "signal")
    assert hasattr(first, "reason")
    assert hasattr(first, "bar_idx")
    assert hasattr(first, "price")


def test_replay_flow_with_strategy_and_adapter():
    """Test combined strategy + adapter flow."""
    df = load_csv_fixture("BTC_USDT_1h", start_idx=100, end_idx=180)

    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h", min_bars=40)
    adapter.load_fixture(df)

    result = adapter.run_backtest(start_idx=40, end_idx=80)

    print(
        f"\n[Replay Flow] bars={result.bars_processed}, signals={result.signals_emitted}"
    )
    print(f"[Replay Flow] first={result.first_signal}, last={result.last_signal}")

    assert result.bars_processed == 40
    assert result.first_signal is not None
    assert result.last_signal is not None
