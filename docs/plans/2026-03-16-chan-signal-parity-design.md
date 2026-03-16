# Chan Signal Parity Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design a parity-validation layer that compares the migrated Chan core inside `/home/cys/projects/hummingbot-chan-migration` against the original Chan signal generation behavior in `/home/cys/projects/crypto-quant-system`, so the team can quantify and control behavioral drift before relying on the forked implementation for execution.

**Architecture:** Treat the original repository’s `ChanTheoryStrategy.generate_signals()` behavior as the current reference signal policy and the migrated `chan_core + chan_adapter` path as the candidate replacement. Build parity tests around shared OHLCV fixtures, explicit comparison rules, and structured mismatch reporting.

**Tech Stack:** Python, pytest, pandas, fixture-based parity comparisons, cross-repo reference loading, structured diff assertions

---

## 1. Why Signal Parity Is the Right Next Step

The fork integration phase successfully moved:
- Chan domain models,
- structural analysis logic,
- incremental cache logic,
- signal mapping/provider layers

into the migration repository.

However, that only proves the forked code is runnable and structurally coherent.
It does **not** yet prove that the forked implementation produces the same trading signals as the original system.

This distinction matters because the new execution host can only be trusted if its upstream Chan signal semantics are close enough to the original strategy behavior.

---

## 2. What Needs To Be Compared

### Original reference path
- `/home/cys/projects/crypto-quant-system/strategy/chan_theory.py`
- specifically: `ChanTheoryStrategy.generate_signals()`

### Forked candidate path
- `/home/cys/projects/hummingbot-chan-migration/src/hummingbot_chan/chan_core/*`
- `/home/cys/projects/hummingbot-chan-migration/src/hummingbot_chan/chan_adapter/*`
- specifically: `ChanSignalProvider.get_signal_from_df()` and its underlying mapping logic

### Important reality
The forked path is not expected to be identical yet. The purpose of parity testing is to:
- detect where drift exists,
- decide which differences are acceptable,
- prioritize which policy details should be reintroduced.

---

## 3. Parity Scope

### In scope
- compare final directional signal outputs on the same input dataframe
- compare representative scenarios across enough OHLCV windows to expose drift
- classify mismatch causes where practical
- preserve repeatable local tests

### Out of scope (for now)
- exact equality for every internal structure object across all inputs
- live exchange execution behavior
- multi-symbol portfolio semantics
- LLM/composite strategy parity

---

## 4. Proposed Comparison Levels

## 4.1 Level 1 — Final signal parity
Compare:
- original output: `BUY` / `SELL` / `HOLD`
- migrated output: `LONG` / `SHORT` / `None/HOLD`

Normalize both into a common parity vocabulary:
- `LONG`
- `SHORT`
- `HOLD`

This is the most important level because execution host behavior depends on final signal intent.

---

## 4.2 Level 2 — Structural precursor parity (optional support)
When signal mismatches occur, inspect precursor outputs such as:
- fractal count
- bi count
- zhongshu count
- buy/sell point presence

This helps determine whether drift comes from:
- structural recognition,
- signal policy simplification,
- or adapter mapping.

---

## 4.3 Level 3 — Reason/policy gap classification
For mismatches, classify likely root cause into buckets such as:
- missing price-buffer logic
- missing beili weighting
- missing zhongshu breakout fallback
- simplified point prioritization
- recent-window mismatch

This level does not have to be fully automated at first, but tests should make investigation easy.

---

## 5. Known Areas of Expected Drift

Based on current review of the migrated code, the likely mismatch zones are:

### 5.1 Signal policy simplification
The forked `mapper.py` compresses Chan buy/sell points into a simpler decision rule than the original strategy.

### 5.2 Price buffer behavior
The original `generate_signals()` includes price-threshold buffer logic around buy/sell point prices.

### 5.3 Beili/backdivergence weighting
The original strategy checks divergence-related support in some branches.

### 5.4 Zhongshu breakout fallback logic
The original strategy includes additional fallback logic based on the latest zhongshu breakout.

### 5.5 Final bi-direction fallback
The original strategy uses the latest bi direction as a final fallback.

These are exactly the kinds of policy elements parity work should surface.

---

## 6. Recommended Test Data Strategy

### Use deterministic OHLCV fixtures
Parity tests should use stable local dataframes, ideally from:
- small hand-crafted fixtures for edge cases,
- and one or more real OHLCV slices from the original project’s data files.

Potential useful fixture sources:
- `/home/cys/projects/crypto-quant-system/data/BTC_USDT_1h.csv`
- `/home/cys/projects/crypto-quant-system/data/ETH_USDT_1h.csv`
- `/home/cys/projects/crypto-quant-system/data/SOL_USDT_1h.csv`

### Recommended initial focus
Start with:
- one symbol,
- one timeframe,
- a few carefully chosen windows,

before expanding to broader fixture sets.

---

## 7. Suggested Parity Test Structure

### 7.1 Reference loader utility
Create a test-side helper that can:
- load the original `ChanTheoryStrategy` safely,
- construct the original strategy with minimal dependencies,
- feed a compatible market-data payload.

### 7.2 Candidate loader utility
Instantiate:
- `ChanSignalProvider`
- with the migrated analyzer/config path.

### 7.3 Signal normalization helper
Normalize outputs to:
- `LONG`
- `SHORT`
- `HOLD`

Example mapping:
- original `Signal.BUY` -> `LONG`
- original `Signal.SELL` -> `SHORT`
- original `Signal.HOLD` -> `HOLD`
- migrated `Signal.LONG` -> `LONG`
- migrated `Signal.SHORT` -> `SHORT`
- migrated `None` -> `HOLD`

---

## 8. Test Categories

### Category A — Basic parity smoke
Use one or two realistic windows and verify whether final signal matches exactly.

### Category B — Divergence-sensitive cases
Use windows likely to trigger buy/sell points with divergence involvement.

### Category C — Zhongshu breakout fallback cases
Use windows likely to trigger the original fallback logic.

### Category D — “No signal / hold” stability
Use windows where both implementations should remain inactive.

### Category E — Mismatch reporting tests
When parity fails, ensure failure output is informative enough to debug root cause.

---

## 9. Suggested File Additions / Modifications

### New files
- `tests/parity/test_chan_signal_parity.py`
- `tests/parity/fixtures.py`
- optionally: `tests/parity/test_chan_signal_mismatch_report.py`

### Optional helper module in repo (if needed)
- `src/hummingbot_chan/chan_adapter/parity_helpers.py`

### Existing files likely to remain untouched at first
- `src/hummingbot_chan/chan_core/*`
- `src/hummingbot_chan/chan_adapter/*`

The first phase of parity work should measure drift before changing behavior.

---

## 10. Success Criteria

Phase 1 parity work is successful when:
- the team can run a deterministic test suite that compares original vs migrated signal outputs,
- mismatches are surfaced clearly,
- the main categories of drift are identified,
- and there is enough evidence to decide whether to:
  - tighten the migrated signal policy toward the original,
  - or accept intentional simplification.

Importantly, success does **not** require perfect parity on day one.
It requires clear measurement.

---

## 11. Recommended Follow-Up Decisions After Parity Results

Once parity tests are running, choose one of these paths explicitly:

### Path A — Tight parity
Refactor migrated mapping/provider logic until outputs closely match the original strategy.

### Path B — Controlled simplification
Keep the migrated logic simpler, but document precisely how and where it differs.

### Path C — Hybrid
Preserve the migrated core but port selected original signal-policy rules:
- price buffers,
- zhongshu breakout fallback,
- final bi fallback,
- divergence weighting.

---

## 12. Recommendation

Implement parity tests before adding more execution complexity or connector realism.

The biggest remaining migration risk is no longer architecture — it is signal semantics drift.
That risk should be measured next, not guessed.
