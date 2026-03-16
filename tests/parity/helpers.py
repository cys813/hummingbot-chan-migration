"""Signal normalization helpers for parity comparison"""

from typing import Optional, Union

ORIGINAL_SIGNAL_MAP = {
    "BUY": "LONG",
    "SELL": "SHORT",
    "HOLD": "HOLD",
}

MIGRATED_SIGNAL_MAP = {
    "LONG": "LONG",
    "SHORT": "SHORT",
    "HOLD": "HOLD",
    "FLAT": "HOLD",
    None: "HOLD",
}


def normalize_original_signal(signal: str) -> str:
    """Normalize original strategy signal to common vocabulary.

    Args:
        signal: Original signal string (BUY, SELL, HOLD)

    Returns:
        Normalized signal: LONG, SHORT, or HOLD
    """
    return ORIGINAL_SIGNAL_MAP.get(signal, "HOLD")


def normalize_migrated_signal(signal: Optional[str]) -> str:
    """Normalize migrated signal to common vocabulary.

    Args:
        signal: Migrated signal (LONG, SHORT, HOLD, FLAT, or None)

    Returns:
        Normalized signal: LONG, SHORT, or HOLD
    """
    if signal is None:
        return "HOLD"
    return MIGRATED_SIGNAL_MAP.get(signal, "HOLD")


def signals_match(ref_signal: str, cand_signal: Optional[str]) -> bool:
    """Check if two signals match after normalization.

    Args:
        ref_signal: Reference/original signal
        cand_signal: Candidate/migrated signal

    Returns:
        True if signals match after normalization
    """
    ref = normalize_original_signal(ref_signal)
    cand = normalize_migrated_signal(cand_signal)
    return ref == cand


MISMATCH_LABELS = {
    "price_buffer_gap": "Price buffer/breakout logic difference",
    "zhongshu_breakout_gap": "Zhongshu breakout fallback difference",
    "fallback_gap": "Final fallback (bi direction) difference",
    "beili_weight_gap": "Beili/divergence weighting difference",
    "point_priority_gap": "Buy/sell point prioritization difference",
    "recent_window_gap": "Recent window/lookback difference",
    "unknown_gap": "Unknown cause - needs investigation",
}


def classify_mismatch(ref_signal: str, cand_signal: Optional[str]) -> str:
    """Classify a signal mismatch into a labeled category.

    This is a heuristic classification - actual root cause
    investigation requires deeper code analysis.

    Args:
        ref_signal: Reference signal
        cand_signal: Candidate signal

    Returns:
        Mismatch classification label
    """
    ref = normalize_original_signal(ref_signal)
    cand = normalize_migrated_signal(cand_signal)

    if ref == cand:
        return "match"

    return "unknown_gap"


def format_parity_result(
    ref_signal: str,
    cand_signal: Optional[str],
    fixture_name: str,
    window: tuple = None,
) -> dict:
    """Format a parity comparison result.

    Args:
        ref_signal: Reference signal
        cand_signal: Candidate signal
        fixture_name: Name of fixture used
        window: Optional window tuple (start, end)

    Returns:
        Dictionary with structured result
    """
    ref_norm = normalize_original_signal(ref_signal)
    cand_norm = normalize_migrated_signal(cand_signal)

    return {
        "fixture": fixture_name,
        "window": window,
        "reference_signal": ref_signal,
        "reference_normalized": ref_norm,
        "candidate_signal": cand_signal,
        "candidate_normalized": cand_norm,
        "match": ref_norm == cand_norm,
        "mismatch_label": classify_mismatch(ref_signal, cand_signal),
    }
