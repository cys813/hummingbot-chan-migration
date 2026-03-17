# Hummingbot Backtest Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the first Hummingbot-native backtest integration path so the migrated Chan signal pipeline can drive Hummingbot-style backtest/simulation flow with minimal custom glue, using Hummingbot as the host for replay, simulated execution, and performance flow.

**Architecture:** Keep `chan_core + chan_adapter` as the custom signal layer, add a minimal Hummingbot-facing signal wrapper and backtest adapter, and prove that one symbol/timeframe can run end-to-end through a Hummingbot-compatible simulation path.

**Tech Stack:** Python, pytest, custom wrapper strategy, backtest adapter, replay fixture integration, Hummingbot-aligned abstractions

---

### Task 1: Add `hb_integration/signal_strategy.py` skeleton

**Files:**
- Create: `src/hummingbot_chan/hb_integration/signal_strategy.py`
- Test: `tests/hb_integration/test_signal_strategy.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.signal_strategy import HummingbotSignalStrategy


def test_signal_strategy_stores_symbol():
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT")
    assert strategy.symbol == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_signal_strategy.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Create a lightweight Hummingbot-facing wrapper that:
- stores symbol/config,
- accepts a `ChanSignalProvider`,
- exposes a method for generating directional intent from market input.

Do not over-model Hummingbot internals yet; keep it a wrapper abstraction first.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_signal_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/signal_strategy.py tests/hb_integration/test_signal_strategy.py
git commit -m "feat: add hummingbot signal strategy wrapper"
```

---

### Task 2: Add `hb_integration/backtest_adapter.py` skeleton

**Files:**
- Create: `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- Test: `tests/hb_integration/test_backtest_adapter.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.backtest_adapter import BacktestAdapter


def test_backtest_adapter_stores_symbol_and_timeframe():
    adapter = BacktestAdapter(symbol="BTC-USDT", timeframe="1h")
    assert adapter.symbol == "BTC-USDT"
    assert adapter.timeframe == "1h"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Create a minimal adapter responsible for:
- holding replay configuration,
- loading or accepting fixture data,
- bridging replay data into the signal strategy wrapper.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/backtest_adapter.py tests/hb_integration/test_backtest_adapter.py
git commit -m "feat: add hummingbot backtest adapter skeleton"
```

---

### Task 3: Connect `ChanSignalProvider` into the Hummingbot-facing signal wrapper

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/signal_strategy.py`
- Test: `tests/hb_integration/test_signal_strategy.py`

**Step 1: Write the failing test**

Add a test showing:
- a dataframe input can be passed into the wrapper,
- the wrapper delegates to `ChanSignalProvider`,
- and returns normalized signal intent.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_signal_strategy.py -q`
Expected: FAIL before integration is wired

**Step 3: Write minimal implementation**

Wire the wrapper to call `ChanSignalProvider` on replay input.
Return a simple normalized result object or signal value that a host/backtest flow can consume.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_signal_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/signal_strategy.py tests/hb_integration/test_signal_strategy.py
git commit -m "feat: wire chan signal provider into hummingbot wrapper"
```

---

### Task 4: Add replay fixture loading to backtest adapter

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- Test: `tests/hb_integration/test_backtest_adapter.py`

**Step 1: Write the failing test**

Add a test where the adapter:
- loads a replay dataframe fixture,
- exposes it for iteration/replay use,
- keeps symbol/timeframe metadata.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: FAIL until replay loading is implemented

**Step 3: Write minimal implementation**

Add fixture-loading or dataframe-accepting behavior using local deterministic OHLCV data.
Keep this host-facing and do not move fixture knowledge into `chan_core`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/backtest_adapter.py tests/hb_integration/test_backtest_adapter.py
git commit -m "feat: add replay fixture support to backtest adapter"
```

---

### Task 5: Add first end-to-end Hummingbot-style replay test

**Files:**
- Create: `tests/hb_integration/test_replay_backtest_flow.py`

**Step 1: Write the failing test**

Add an end-to-end test that:
- loads a deterministic replay window,
- routes bars through the backtest adapter,
- calls the Hummingbot-facing signal wrapper,
- records at least one directional signal during the replay.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_replay_backtest_flow.py -q`
Expected: FAIL until flow is wired together

**Step 3: Write minimal implementation**

Make the replay adapter and signal wrapper cooperate to run a deterministic replay sequence.
This test does not need full Hummingbot engine integration yet; it should prove the host-facing path is viable.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_replay_backtest_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_integration/test_replay_backtest_flow.py
git commit -m "test: add hummingbot-style replay backtest flow"
```

---

### Task 6: Add minimal result/summary capture for replay run

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- Test: `tests/hb_integration/test_backtest_adapter.py`

**Step 1: Write the failing test**

Add a test that verifies the adapter can summarize a replay run with fields such as:
- bars processed
- signals emitted
- first/last signal

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: FAIL until summary capture exists

**Step 3: Write minimal implementation**

Add lightweight summary/result capture for runtime inspection.
This does not need to replace Hummingbot performance reporting; it only needs to make the first integration testable and inspectable.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_backtest_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/backtest_adapter.py tests/hb_integration/test_backtest_adapter.py
git commit -m "feat: add replay summary capture for backtest adapter"
```

---

### Task 7: Add README note about Hummingbot-first backtest direction and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- that the repo now uses Hummingbot-style host integration as the preferred simulation direction,
- that `chan_core + chan_adapter` remains custom signal logic,
- that execution/backtest hosting should be delegated to Hummingbot as much as practical.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: document hummingbot-first backtest integration direction"
```

---

## Final Verification Checklist

Before claiming this first Hummingbot backtest integration pass is complete, verify with fresh evidence that:
- Hummingbot-facing wrapper exists,
- backtest adapter exists,
- replay data can drive the wrapper,
- at least one deterministic replay flow runs end-to-end,
- summary/output is inspectable,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
