# Native Runtime Contract Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement a cleaner, explicit runtime contract for the native Hummingbot integration path so that the migrated Chan strategy can be invoked through a predictable DataFrame-first entrypoint with structured outputs, while preserving backward compatibility for transitional helpers.

**Architecture:** Tighten `native_strategy.py` and `native_bridge.py` around a canonical DataFrame input contract and an explicit primary run method. Older compatibility helpers may remain, but they should no longer define the preferred runtime path.

**Tech Stack:** Python, pandas, pytest, dataclasses, explicit runtime contract design

---

### Task 1: Add explicit DataFrame-first evaluation path to `native_strategy.py`

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_native_strategy.py`

**Step 1: Write the failing test**

Add or refine a test that treats DataFrame evaluation as the canonical entrypoint.
For example:

```python
import pandas as pd
from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy


def test_native_strategy_evaluate_df_is_primary_dataframe_entrypoint():
    df = pd.DataFrame({
        "close": [1,2,3,4,5,6],
        "high": [1,2,3,4,5,6],
        "low": [1,1,2,3,4,5],
        "volume": [10,10,10,10,10,10],
    })
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=3)
    result = strategy.evaluate_df(df)
    assert result is None or hasattr(result, "action")
```

**Step 2: Run test to verify it fails or exposes ambiguity**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: FAIL or unclear behavior before contract cleanup

**Step 3: Write minimal implementation**

Make `evaluate_df()` the clearly documented primary evaluation path.
Keep `on_tick()` / `on_candle()` only as helper/compatibility wrappers.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_native_strategy.py
git commit -m "refactor: make dataframe evaluation primary in native strategy"
```

---

### Task 2: Add explicit DataFrame translation helper in `native_bridge.py`

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_bridge.py`

**Step 1: Write the failing test**

Add a test for a clearly named method such as `to_dataframe()` that:
- accepts supported input formats,
- returns canonical DataFrame output,
- enforces required columns.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: FAIL before explicit DataFrame-first helper exists

**Step 3: Write minimal implementation**

Implement a clear public method such as:
- `to_dataframe(market_input)`

Use this as the preferred translation entrypoint, rather than relying on internal ad hoc translation.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_bridge.py
git commit -m "feat: add explicit dataframe translation helper for native bridge"
```

---

### Task 3: Introduce a primary `run_native_backtest` entrypoint

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add a test that calls a clearly named primary method such as:
- `run_native_backtest(df=...)`

and asserts it returns a structured result.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL before primary entrypoint exists

**Step 3: Write minimal implementation**

Add a clearly documented primary entry method that:
- accepts canonical DataFrame input,
- runs the native strategy over replay data,
- returns structured summary output.

Retain older `run_backtest(...)` helper only if needed for compatibility, but ensure docs and tests prefer the new method.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_engine_flow.py
git commit -m "feat: add primary native backtest entrypoint"
```

---

### Task 4: Strengthen structured result contract

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Possibly modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_backtest_adapter.py`
- Test: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add tests requiring the primary native result to expose at least:
- `bars_processed`
- `signals_emitted`
- `first_signal`
- `last_signal`
- `signal_history`
- possibly `symbol` and `timeframe`

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_backtest_adapter.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL or incomplete result behavior before result contract is tightened

**Step 3: Write minimal implementation**

Strengthen the result dataclass so the native run path always returns a consistent summary object.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_backtest_adapter.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_backtest_adapter.py tests/hb_integration/test_native_engine_flow.py
git commit -m "feat: strengthen native runtime result contract"
```

---

### Task 5: Clarify old helper modules as secondary in tests and docs

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/signal_strategy.py`
- Modify: `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- Test: `tests/hb_integration/test_signal_strategy.py`
- Test: `tests/hb_integration/test_backtest_adapter.py`

**Step 1: Write or update tests**

Ensure tests encode the intended hierarchy:
- native path is primary,
- older wrapper/replay helpers remain secondary or compatibility shims.

**Step 2: Run test to verify it fails or exposes ambiguity**

Run: `pytest tests/hb_integration -q`
Expected: FAIL or ambiguous expectations before hierarchy is documented in test expectations

**Step 3: Write minimal implementation**

Update comments/docstrings/surface semantics so the distinction is unambiguous.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/signal_strategy.py src/hummingbot_chan/hb_integration/backtest_adapter.py tests/hb_integration
git commit -m "refactor: make native runtime contract the documented primary path"
```

---

### Task 6: Add a minimal manual smoke example or helper test

**Files:**
- Modify: `README.md`
- Optionally create: `tests/hb_integration/test_manual_example.py`

**Step 1: Write the failing test or example expectation**

Create or encode a minimal invocation example using:
- DataFrame input,
- primary native run entrypoint,
- structured result output.

This can be a test or a README-verified example.

**Step 2: Run test to verify it fails or reveals missing clarity**

Run: `pytest tests/hb_integration/test_manual_example.py -q`
Expected: FAIL if you choose a test and the example path is not yet stable

**Step 3: Write minimal implementation**

Add a simple, copy-pastable example of the preferred native run contract.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_manual_example.py -q`
Expected: PASS (if test added)

**Step 5: Commit**

```bash
git add README.md tests/hb_integration/test_manual_example.py
git commit -m "docs: add manual native runtime usage example"
```

---

### Task 7: Run full verification

**Step 1: Run full suite**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 2: Commit final contract cleanup if needed**

```bash
git add .
git commit -m "refactor: finalize native runtime contract cleanup"
```

---

## Final Verification Checklist

Before claiming contract cleanup is complete, verify with fresh evidence that:
- DataFrame is the documented canonical input,
- there is one clearly named primary native run entrypoint,
- structured output is stable and inspectable,
- older helpers are clearly secondary,
- the native path can be invoked without guessing hidden input conventions,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
