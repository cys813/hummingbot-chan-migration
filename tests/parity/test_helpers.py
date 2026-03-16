import pytest
from tests.parity.helpers import (
    normalize_original_signal,
    normalize_migrated_signal,
    signals_match,
    classify_mismatch,
    format_parity_result,
    MISMATCH_LABELS,
)


def test_signal_normalization_maps_reference_and_candidate_to_common_vocabulary():
    assert normalize_original_signal("BUY") == "LONG"
    assert normalize_original_signal("SELL") == "SHORT"
    assert normalize_original_signal("HOLD") == "HOLD"


def test_migrated_signal_normalization():
    assert normalize_migrated_signal("LONG") == "LONG"
    assert normalize_migrated_signal("SHORT") == "SHORT"
    assert normalize_migrated_signal("HOLD") == "HOLD"
    assert normalize_migrated_signal("FLAT") == "HOLD"
    assert normalize_migrated_signal(None) == "HOLD"


def test_signals_match():
    assert signals_match("BUY", "LONG") is True
    assert signals_match("SELL", "SHORT") is True
    assert signals_match("HOLD", "HOLD") is True
    assert signals_match("BUY", "SHORT") is False
    assert signals_match("HOLD", "LONG") is False


def test_classify_mismatch_returns_label():
    label = classify_mismatch("BUY", "SHORT")
    assert label in MISMATCH_LABELS or label == "unknown_gap"


def test_format_parity_result():
    result = format_parity_result(
        ref_signal="BUY",
        cand_signal="LONG",
        fixture_name="BTC_USDT_1h",
        window=(0, 100),
    )
    assert result["match"] is True
    assert result["reference_normalized"] == "LONG"
    assert result["candidate_normalized"] == "LONG"


def test_format_parity_result_mismatch():
    result = format_parity_result(
        ref_signal="BUY",
        cand_signal="SHORT",
        fixture_name="BTC_USDT_1h",
        window=(0, 100),
    )
    assert result["match"] is False
