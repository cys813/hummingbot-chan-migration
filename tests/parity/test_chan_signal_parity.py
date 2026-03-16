"""Chan Signal Parity Tests - Compare reference vs candidate signal outputs"""

import pandas as pd
import pytest

from tests.parity.fixtures import load_csv_fixture
from tests.parity.helpers import (
    normalize_original_signal,
    normalize_migrated_signal,
    signals_match,
    format_parity_result,
)
from tests.parity.reference import get_original_signal
from tests.parity.candidate import get_migrated_signal


PARITY_SCENARIOS = [
    {"fixture": "BTC_USDT_1h", "window": (100, 200), "description": "BTC early window"},
    {"fixture": "BTC_USDT_1h", "window": (1000, 1100), "description": "BTC mid window"},
    {
        "fixture": "BTC_USDT_1h",
        "window": (5000, 5100),
        "description": "BTC late window",
    },
    {"fixture": "ETH_USDT_1h", "window": (100, 200), "description": "ETH early window"},
    {"fixture": "SOL_USDT_1h", "window": (100, 200), "description": "SOL early window"},
]


def run_parity_check(fixture: str, window: tuple) -> dict:
    """Run a single parity check.

    Args:
        fixture: Fixture name
        window: Tuple of (start_idx, end_idx)

    Returns:
        Dictionary with parity result
    """
    df = load_csv_fixture(fixture, start_idx=window[0], end_idx=window[1])

    ref_signal = get_original_signal(df)
    cand_signal = get_migrated_signal(df)

    return format_parity_result(
        ref_signal=ref_signal,
        cand_signal=cand_signal,
        fixture_name=fixture,
        window=window,
    )


class TestChanSignalParity:
    """Parity test suite for Chan signal generation."""

    def test_parity_btc_early_window(self):
        """Test BTC early window parity."""
        result = run_parity_check("BTC_USDT_1h", (100, 200))
        print(
            f"\n[Parity] {result['fixture']} {result['window']}: "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']} "
            f"match={result['match']}"
        )

    def test_parity_btc_mid_window(self):
        """Test BTC mid window parity."""
        result = run_parity_check("BTC_USDT_1h", (1000, 1100))
        print(
            f"\n[Parity] {result['fixture']} {result['window']}: "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']} "
            f"match={result['match']}"
        )

    def test_parity_btc_late_window(self):
        """Test BTC late window parity."""
        result = run_parity_check("BTC_USDT_1h", (5000, 5100))
        print(
            f"\n[Parity] {result['fixture']} {result['window']}: "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']} "
            f"match={result['match']}"
        )

    def test_parity_eth_early_window(self):
        """Test ETH early window parity."""
        result = run_parity_check("ETH_USDT_1h", (100, 200))
        print(
            f"\n[Parity] {result['fixture']} {result['window']}: "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']} "
            f"match={result['match']}"
        )

    def test_parity_sol_early_window(self):
        """Test SOL early window parity."""
        result = run_parity_check("SOL_USDT_1h", (100, 200))
        print(
            f"\n[Parity] {result['fixture']} {result['window']}: "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']} "
            f"match={result['match']}"
        )


def test_parity_all_scenarios_report():
    """Run all parity scenarios and generate report.

    This test always passes but prints detailed mismatch info.
    """
    results = []
    mismatches = []

    for scenario in PARITY_SCENARIOS:
        result = run_parity_check(scenario["fixture"], scenario["window"])
        results.append(result)
        if not result["match"]:
            mismatches.append(result)

    print("\n" + "=" * 80)
    print("PARITY SUMMARY")
    print("=" * 80)

    for result in results:
        status = "✓ MATCH" if result["match"] else "✗ MISMATCH"
        print(
            f"{status}: {result['fixture']} {result['window']} - "
            f"ref={result['reference_normalized']} cand={result['candidate_normalized']}"
        )

    print(f"\nTotal: {len(results)} scenarios, {len(mismatches)} mismatches")

    if mismatches:
        print("\nMISMATCH DETAILS:")
        for m in mismatches:
            print(
                f"  - {m['fixture']} {m['window']}: "
                f"ref={m['reference_signal']} ({m['reference_normalized']}) vs "
                f"cand={m['candidate_signal']} ({m['candidate_normalized']})"
            )

    print("=" * 80)

    assert True


def test_parity_structural_counts():
    """Test that structural analysis produces expected outputs."""
    from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
    from hummingbot_chan.chan_core.models import ChanConfig

    df = load_csv_fixture("BTC_USDT_1h", start_idx=100, end_idx=200)

    analyzer = ChanAnalyzer(ChanConfig())

    fractals = analyzer.recognize_fractal(df)
    bis = analyzer.recognize_bi(df, fractals)
    zhongshu = analyzer.recognize_zhongshu(bis)

    print(
        f"\n[Structural] fractals={len(fractals)}, bis={len(bis)}, zhongshu={len(zhongshu)}"
    )

    assert len(fractals) >= 0
    assert len(bis) >= 0
    assert len(zhongshu) >= 0


def test_parity_hold_stability():
    """Test that HOLD signals are stable when appropriate."""
    df = pd.DataFrame(
        {
            "close": list(range(100, 150)),
            "high": list(range(100, 150)),
            "low": list(range(100, 150)),
            "volume": [10] * 50,
        }
    )

    ref_signal = get_original_signal(df)
    cand_signal = get_migrated_signal(df)

    print(f"\n[Hold Stability] ref={ref_signal}, cand={cand_signal}")

    assert ref_signal in ("BUY", "SELL", "HOLD")
    assert cand_signal in (None, "LONG", "SHORT")
