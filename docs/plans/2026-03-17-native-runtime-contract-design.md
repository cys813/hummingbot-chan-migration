# Native Runtime Contract Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Define a cleaner runtime contract for the native Hummingbot integration path so that the migrated Chan strategy can be run through a stable, explicit interface instead of relying on loosely inferred input formats and test-oriented internal calling conventions.

**Architecture:** Keep the existing `native_strategy.py` and `native_bridge.py`, but tighten the contract between caller and host-facing strategy integration. The design should reduce ambiguity around accepted input types, establish one primary run entrypoint, and make the native path easier to use, test, and evolve toward fuller Hummingbot-native hosting.

**Tech Stack:** Python, pandas, dataclasses, explicit host-facing API design, deterministic replay inputs

---

## 1. Why This Contract Cleanup Is Needed

The native integration phase has already produced:
- `native_strategy.py`
- `native_bridge.py`
- native-integration tests
- a passing full test suite

However, direct manual execution exposed an important gap:
- the native path works for tests,
- but the runtime-facing contract is still too internal and ambiguous.

Symptoms include:
- needing `PYTHONPATH=src` manually,
- uncertainty about whether callers should pass dataframes, candle lists, or dicts,
- confusion about what `run_backtest()` should accept,
- and a mismatch between intuitive usage and current implementation signatures.

This means the integration layer exists, but its **runtime contract is not yet stable enough to serve as a clean primary entrypoint**.

---

## 2. Primary Design Objective

The objective is not to redesign strategy logic.
It is to make the native path **predictable to call**.

By the end of this contract phase, a caller should know clearly:
- what the official native entrypoint is,
- what input type it expects,
- what output it returns,
- and which older modules are now secondary.

---

## 3. Current Contract Problems

## 3.1 `NativeChanStrategy.on_tick()` is too permissive
It currently accepts loosely typed dictionaries and internally guesses how to convert them into dataframes.

### Problem
This makes it hard to know what the host-facing API truly is.

### Design direction
Reduce ambiguity by distinguishing:
- a pure dataframe evaluation path,
- and a host-facing candle-window evaluation path.

---

## 3.2 `NativeBridge.run_backtest()` is too specialized and under-signaled
It currently accepts a candle list and internally owns the strategy instance, which makes it harder to treat as a generic primary host entrypoint.

### Problem
This is convenient for internal tests, but awkward for manual and future host usage.

### Design direction
Expose a cleaner primary method that works from a dataframe or clearly named replay input object.

---

## 3.3 No single “official” runtime entrypoint exists
There is not yet one obvious function/class method that says:
- “This is how you run the native backtest-style path.”

### Design direction
Define one official run contract and mark others as helpers or transitional interfaces.

---

## 4. Proposed Contract Model

## 4.1 Canonical input type: DataFrame
The primary runtime contract should accept:
- `pandas.DataFrame`

with required columns:
- `close`
- `high`
- `low`
- `volume`
- optional: `timestamp`, `open`

### Why DataFrame should be canonical
- the Chan core already works naturally on DataFrames
- replay fixtures already exist in that form
- it is the clearest format for deterministic backtest/replay usage
- host adapters can always convert other types into DataFrames

### Implication
List/dict inputs may remain supported internally, but they should be clearly treated as adapter-only convenience inputs, not the primary public contract.

---

## 4.2 One primary backtest entrypoint
Introduce or formalize a primary method such as:
- `run_native_backtest(df, symbol, timeframe, min_bars, ...)`

This could be:
- a top-level helper function,
- a classmethod,
- or an instance method on `NativeBridge`.

### Required properties
- explicit parameters
- DataFrame-first
- deterministic output
- no hidden assumptions about strategy injection

### Design preference
A named top-level or clearly named method is better than overloading a generic `run_backtest()` with ambiguous input semantics.

---

## 4.3 Explicit output contract
The primary runtime contract should return a structured result object containing at least:
- `bars_processed`
- `signals_emitted`
- `first_signal`
- `last_signal`
- `signal_history`
- possibly: `symbol`, `timeframe`

### Why this matters
A stable output contract makes both testing and future CLI/manual usage much easier.

---

## 5. Proposed Interface Roles

## 5.1 `NativeChanStrategy`
Should become responsible for:
- turning a DataFrame or candle window into signal intent,
- remaining close to host-facing strategy semantics.

### Preferred explicit public methods
- `evaluate_df(df)` → primary pure evaluation path
- optionally `evaluate_window(df)` as a more semantic alias

### Less preferred as primary public API
- `on_tick(dict)`
- `on_candle(dict)`

These can remain as compatibility helpers but should not be the recommended main interface.

---

## 5.2 `NativeBridge`
Should become responsible for:
- translating host inputs to the canonical DataFrame contract,
- providing the official replay/native backtest entrypoint,
- returning structured run results.

### Preferred explicit public methods
- `to_dataframe(...)`
- `run_native_backtest(df=..., ...)`

### Less preferred as primary public API
- a `run_backtest(candles: List[Dict])` method that silently encodes assumptions.

---

## 5.3 Older `signal_strategy.py` and `backtest_adapter.py`
These should remain secondary/transitional.

The contract design should make that status visible through:
- naming,
- docstrings,
- and README usage examples.

---

## 6. Suggested New or Updated API Surface

### Candidate approach

#### `native_strategy.py`
- `evaluate_df(df: pd.DataFrame) -> NativeSignalAction | None`
- optional: `evaluate_window(df: pd.DataFrame) -> NativeSignalAction | None`

#### `native_bridge.py`
- `to_dataframe(market_input) -> pd.DataFrame`
- `run_native_backtest(df: pd.DataFrame, symbol: str, timeframe: str = "1h", ...) -> NativeBacktestResult`

### Optional new file if needed
- `src/hummingbot_chan/hb_integration/native_runtime.py`

This file could expose a single official runtime helper and keep bridge/strategy internals cleaner.

---

## 7. Documentation Expectations

The native contract should be obvious from docs and examples.

### README should clearly answer
- what is the primary native backtest entrypoint?
- what input format should callers use?
- what do they get back?
- which older modules are transitional?

A user should not need to inspect tests to understand how to run the native path.

---

## 8. Validation Strategy

### Validation layer 1
Contract tests should assert that the primary entrypoint accepts DataFrame input and returns structured results.

### Validation layer 2
Backward-compatible helpers may still be tested, but should not be confused with the preferred path.

### Validation layer 3
A manual smoke example should be runnable with a short snippet or script, without needing to guess input shapes.

---

## 9. Suggested File Touches

### Likely modified files
- `src/hummingbot_chan/hb_integration/native_strategy.py`
- `src/hummingbot_chan/hb_integration/native_bridge.py`
- `README.md`
- tests under `tests/hb_integration/`

### Optional new file
- `src/hummingbot_chan/hb_integration/native_runtime.py`

Only add the extra file if it noticeably clarifies the runtime contract.

---

## 10. Acceptance Criteria

This design is successful when implementation can ensure all of the following:
- there is one clearly documented primary native runtime/backtest entrypoint,
- DataFrame is the canonical input contract,
- output is returned as a structured summary/result,
- helper/compatibility interfaces remain secondary and are labeled as such,
- manual/native replay invocation becomes straightforward and unsurprising.

---

## 11. Recommendation

Do a focused contract cleanup before further host complexity.

The project no longer needs more architectural ambition right now.
It needs a crisp, boring, reliable way to **run the native path intentionally**.
