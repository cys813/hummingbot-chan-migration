# Hummingbot Native Engine Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the first true Hummingbot-native host integration milestone by connecting the migrated Chan signal pipeline to native strategy/backtest-facing abstractions, reducing reliance on repo-local replay glue and moving closer to Hummingbot-managed simulation behavior.

**Architecture:** Evolve the current `hb_integration` layer from a lightweight wrapper into a host-native integration layer. Keep `chan_core + chan_adapter` unchanged as the signal layer, but add native strategy and bridge components that make Hummingbot-native backtest execution the primary target path for one minimal single-symbol backtest scenario.

**Tech Stack:** Python, pytest, Hummingbot-native strategy-facing abstractions, native host bridge layer, custom signal wrappers, minimal single-symbol host integration

---

### Task 1: Add `hb_integration/native_strategy.py` skeleton

**Files:**
- Create: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_native_strategy.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy


def test_native_strategy_stores_symbol():
    strategy = NativeChanStrategy(symbol="BTC-USDT")
    assert strategy.symbol == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Create a native-strategy-facing wrapper that:
- stores symbol/config,
- accepts Chan signal provider dependencies,
- is explicitly intended to represent the Hummingbot-native host path.

Do not over-model full Hummingbot internals yet; establish the native wrapper boundary first.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_native_strategy.py
git commit -m "feat: add native chan strategy wrapper"
```

---

### Task 2: Add `hb_integration/native_bridge.py` skeleton

**Files:**
- Create: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_bridge.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.native_bridge import NativeBridge


def test_native_bridge_stores_symbol_and_timeframe():
    bridge = NativeBridge(symbol="BTC-USDT", timeframe="1h")
    assert bridge.symbol == "BTC-USDT"
    assert bridge.timeframe == "1h"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Create a bridge object responsible for translating between Hummingbot-native host-facing inputs and the repo’s Chan signal layer.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_bridge.py
git commit -m "feat: add native bridge skeleton"
```

---

### Task 3: Connect `ChanSignalProvider` to native strategy wrapper

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_native_strategy.py`

**Step 1: Write the failing test**

Add a test showing that:
- native strategy receives host-facing market input,
- uses `ChanSignalProvider`,
- returns normalized directional intent.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: FAIL before provider integration is wired

**Step 3: Write minimal implementation**

Wire the native strategy wrapper to call `ChanSignalProvider` and expose a host-consumable action/signal result.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_native_strategy.py
git commit -m "feat: wire chan signal provider into native strategy wrapper"
```

---

### Task 4: Add native bridge input translation helpers

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_bridge.py`

**Step 1: Write the failing test**

Add tests showing the bridge can:
- accept a host/native input payload,
- convert it into the dataframe or replay window shape required by `ChanSignalProvider`,
- preserve symbol/timeframe context.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: FAIL until translation logic exists

**Step 3: Write minimal implementation**

Implement deterministic translation helpers that keep Hummingbot-facing concerns out of `chan_core` and `chan_adapter`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_bridge.py
git commit -m "feat: add native bridge translation helpers"
```

---

### Task 5: Add first native-engine-style integration flow test

**Files:**
- Create: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add an end-to-end test that:
- creates native strategy wrapper,
- creates native bridge,
- feeds deterministic replay input through the native path,
- verifies a single-symbol backtest-style run can produce directional outputs without using the older lightweight replay wrapper as the primary API.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until native path is wired together

**Step 3: Write minimal implementation**

Create the smallest viable native-integration flow that proves the native path is usable.
This does not need to be full Hummingbot engine binding yet, but it must move beyond the older replay-wrapper abstraction.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_integration/test_native_engine_flow.py
git commit -m "test: add native engine integration flow"
```

---

### Task 6: De-emphasize old lightweight wrapper as primary path

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/signal_strategy.py`
- Modify: `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- Test: existing tests as needed

**Step 1: Write or update tests**

Add/update tests to clarify that:
- `signal_strategy.py` and `backtest_adapter.py` are now transitional or helper layers,
- the native wrapper/bridge path is the preferred integration target.

**Step 2: Run tests to verify they fail or expose ambiguity**

Run: `pytest tests/hb_integration -q`
Expected: FAIL or ambiguity before role clarification is encoded

**Step 3: Write minimal implementation**

Update docs/comments or minor interfaces so the intended hierarchy is clear:
- native path = primary
- older wrapper/replay path = secondary/test harness

**Step 4: Run tests to verify they pass**

Run: `pytest tests/hb_integration -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/signal_strategy.py src/hummingbot_chan/hb_integration/backtest_adapter.py tests/hb_integration
git commit -m "refactor: make native host integration path primary"
```

---

### Task 7: Update README and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- that the repo now has a native-integration target path,
- what `native_strategy.py` and `native_bridge.py` do,
- that older replay/backtest glue remains transitional.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: document native engine integration direction"
```

---

## Final Verification Checklist

Before claiming this native engine integration milestone is complete, verify with fresh evidence that:
- native strategy wrapper exists,
- native bridge exists,
- Chan signal provider is callable from the native wrapper,
- a first native-integration-style flow runs end-to-end,
- the native path is clearly marked primary over the earlier lightweight glue,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
