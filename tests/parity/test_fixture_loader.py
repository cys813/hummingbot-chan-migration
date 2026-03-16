import pandas as pd
from tests.parity.fixtures import load_csv_fixture, get_fixture_info, FIXTURE_ALIASES


def test_load_csv_fixture_returns_dataframe():
    df = load_csv_fixture("BTC_USDT_1h")
    assert df is not None
    assert len(df) > 0


def test_load_csv_fixture_has_required_columns():
    df = load_csv_fixture("BTC_USDT_1h")
    assert "close" in df.columns
    assert "high" in df.columns
    assert "low" in df.columns
    assert "volume" in df.columns


def test_load_csv_fixture_windowing():
    df = load_csv_fixture("BTC_USDT_1h", start_idx=0, end_idx=100)
    assert len(df) == 100


def test_fixture_aliases_available():
    assert "BTC_USDT_1h" in FIXTURE_ALIASES
    assert "ETH_USDT_1h" in FIXTURE_ALIASES


def test_get_fixture_info():
    info = get_fixture_info("BTC_USDT_1h")
    assert info["alias"] == "BTC_USDT_1h"
    assert info["total_bars"] > 0
    assert "close" in info["columns"]
