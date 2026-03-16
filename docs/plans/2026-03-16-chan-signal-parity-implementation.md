# Chan Signal Parity Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement deterministic parity tests that compare the original Chan signal behavior in `/home/cys/projects/crypto-quant-system` against the migrated Chan core + adapter signal path in `/home/cys/projects/hummingbot-chan-migration`, so signal drift is measured before further execution integration.

**Architecture:** Add test-side parity helpers, fixture loading, signal normalization, and comparison suites that treat the original `ChanTheoryStrategy.generate_signals()` as the current reference policy and the migrated `ChanSignalProvider.get_signal_from_df()` as the candidate replacement.

**Tech Stack:** Python, pytest, pandas, fixture-based comparisons, test-side cross-repo helpers, deterministic signal normalization

---

### Task 1: Add parity fixture loader utilities

**Files:**
- Create: `tests/parity/fixtures.py`
- Test: `tests/parity/test_fixture_loader.py`

**Step 1: Write the failing test**

```python
from tests.parity.fixtures import load_csv_fixture


def test_load_csv_fixture_returns_dataframe():
    df = load_csv_fixture("BTC_USDT_1h")
    assert df is not None
    assert len(df) > 0
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/parity/test_fixture_loader.py -q`
Expected: FAIL because parity fixtures module does not exist yet

**Step 3: Write minimal implementation**

Add helper utilities that can load deterministic OHLCV fixture data from the original quant repo’s data directory.
Support a small alias mapping such as `BTC_USDT_1h` -> source CSV path.

**Step 4: Run test to verify it passes**

Run: `pytest tests/parity/test_fixture_loader.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/parity/fixtures.py tests/parity/test_fixture_loader.py
git commit -m "test: add parity fixture loader utilities"
```

---

### Task 2: Add signal normalization helpers for parity comparison

**Files:**
- Create: `tests/parity/helpers.py`
- Test: `tests/parity/test_helpers.py`

**Step 1: Write the failing test**

```python
from tests.parity.helpers import normalize_original_signal, normalize_migrated_signal


def test_signal_normalization_maps_reference_and_candidate_to_common_vocabulary():
    assert normalize_original_signal("BUY") == "LONG"
    assert normalize_original_signal("SELL") == "SHORT"
    assert normalize_original_signal("HOLD") == "HOLD"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/parity/test_helpers.py -q`
Expected: FAIL because helpers module does not exist yet

**Step 3: Write minimal implementation**

Add normalization helpers that map:
- original `BUY/SELL/HOLD`
- migrated `LONG/SHORT/None/HOLD`

into a common vocabulary:
- `LONG`
- `SHORT`
- `HOLD`

**Step 4: Run test to verify it passes**

Run: `pytest tests/parity/test_helpers.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/parity/helpers.py tests/parity/test_helpers.py
git commit -m "test: add signal normalization helpers for parity"
```

---

### Task 3: Add original-strategy reference wrapper for test-side usage

**Files:**
- Create: `tests/parity/reference.py`
- Test: `tests/parity/test_reference_wrapper.py`

**Step 1: Write the failing test**

```python
from tests.parity.reference import load_original_chan_reference


def test_reference_wrapper_exposes_signal_callable():
    ref = load_original_chan_reference(symbol="BTC/USDT")
    assert callable(ref)
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/parity/test_reference_wrapper.py -q`
Expected: FAIL because reference wrapper does not exist yet

**Step 3: Write minimal implementation**

Implement a test-only wrapper that safely imports the original repo’s `ChanTheoryStrategy`, constructs it with a minimal dummy exchange dependency, and exposes a callable that returns the original signal for a market-data payload.

Keep this wrapper inside `tests/parity/` so production code does not depend on the source repo.

**Step 4: Run test to verify it passes**

Run: `pytest tests/parity/test_reference_wrapper.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/parity/reference.py tests/parity/test_reference_wrapper.py
git commit -m "test: add original chan strategy reference wrapper"
```

---

### Task 4: Add candidate wrapper for migrated Chan signal provider

**Files:**
- Create: `tests/parity/candidate.py`
- Test: `tests/parity/test_candidate_wrapper.py`

**Step 1: Write the failing test**

```python
from tests.parity.candidate import load_migrated_chan_candidate


def test_candidate_wrapper_exposes_signal_callable():
    candidate = load_migrated_chan_candidate(symbol="BTC/USDT")
    assert callable(candidate)
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/parity/test_candidate_wrapper.py -q`
Expected: FAIL because wrapper does not exist yet

**Step 3: Write minimal implementation**

Add a thin test-side wrapper around the migrated `ChanSignalProvider` so parity tests can evaluate the forked candidate on the same dataframes as the original reference.

**Step 4: Run test to verify it passes**

Run: `pytest tests/parity/test_candidate_wrapper.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/parity/candidate.py tests/parity/test_candidate_wrapper.py
git commit -m "test: add migrated chan candidate wrapper"
```

---

### Task 5: Add first parity smoke test on one realistic fixture

**Files:**
- Create: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Add a parity smoke test that:
- loads a realistic OHLCV fixture (e.g. BTC_USDT_1h)
- computes original signal
- computes migrated signal
- compares normalized outputs

Initially, allow the test to fail if parity does not hold.
This is an intentional measurement test.

**Step 2: Run test to verify it fails or reveals mismatch**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: either FAIL on mismatch or FAIL because parity harness is incomplete

**Step 3: Write minimal implementation**

Implement the test harness, fixture slicing, and output comparison.
If exact equality is not yet achievable, make mismatch reporting clear and structured.

**Step 4: Run test to verify it reports useful output**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: PASS if parity holds, or informative FAIL if drift exists

**Step 5: Commit**

```bash
git add tests/parity/test_chan_signal_parity.py
git commit -m "test: add first chan signal parity smoke test"
```

---

### Task 6: Add mismatch classification helpers

**Files:**
- Modify: `tests/parity/helpers.py`
- Test: `tests/parity/test_helpers.py`

**Step 1: Write the failing test**

Add tests for a helper that classifies mismatch labels such as:
- `price_buffer_gap`
- `zhongshu_breakout_gap`
- `fallback_gap`
- `unknown_gap`

**Step 2: Run test to verify it fails**

Run: `pytest tests/parity/test_helpers.py -q`
Expected: FAIL until classification helpers exist

**Step 3: Write minimal implementation**

Implement a small helper for parity report labeling. It does not need to be perfect initially, just useful for investigation.

**Step 4: Run test to verify it passes**

Run: `pytest tests/parity/test_helpers.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/parity/helpers.py tests/parity/test_helpers.py
git commit -m "test: add parity mismatch classification helpers"
```

---

### Task 7: Add multiple fixture/window parity scenarios

**Files:**
- Modify: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Expand parity coverage to multiple realistic windows and/or symbols.
Examples:
- BTC_USDT_1h selected window
- ETH_USDT_1h selected window
- one mostly-hold window
- one likely breakout window

**Step 2: Run test to verify it fails or reveals drift**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: either more mismatch evidence or incomplete fixture handling

**Step 3: Write minimal implementation**

Add scenario table(s) and structured assertions/reporting.
If mismatches remain, ensure failure output clearly states reference vs candidate signals.

**Step 4: Run test to verify it produces meaningful parity results**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: meaningful PASS/FAIL with clear parity evidence

**Step 5: Commit**

```bash
git add tests/parity/test_chan_signal_parity.py
git commit -m "test: expand chan signal parity coverage"
```

---

### Task 8: Add README note and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Add a brief note describing:
- why signal parity tests exist,
- what they compare,
- that parity may initially surface drift rather than immediate equality.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite runs successfully, or parity tests intentionally expose documented mismatches.

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: document chan signal parity testing"
```

---

## Final Verification Checklist

Before claiming parity work is complete, verify with fresh evidence that:
- fixture loaders work,
- reference and candidate wrappers both run on shared fixture data,
- signal normalization is deterministic,
- at least one realistic parity comparison is executed,
- mismatch reporting is useful enough to guide the next policy decision,
- full suite outcome is reported honestly (including intentional parity failures, if any).

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite runs with clear evidence of parity status
