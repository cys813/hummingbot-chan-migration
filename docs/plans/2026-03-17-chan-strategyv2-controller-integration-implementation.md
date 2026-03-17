# Chan StrategyV2 Controller Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the first end-to-end integration of the migrated Chan strategy into Hummingbot’s native `strategy_v2` backtesting architecture by creating a controller/config pair that can be run through `BacktestingEngineBase`.

**Architecture:** Keep `chan_core + chan_adapter` as the strategy brain, and add a thin `strategy_v2` controller/config layer that uses Hummingbot-native backtesting infrastructure for market replay, executor simulation, and result generation. Do not reintroduce a second standalone host loop.

**Tech Stack:** Python, Hummingbot `strategy_v2` controller interfaces, backtesting engine integration, pytest, config/controller glue

---

### Task 1: Inspect and model against an existing directional trading controller pattern

**Files:**
- Create: `docs/plans/strategyv2-controller-notes.md` (small internal reference note)

**Step 1: Inspect source**

Review relevant Hummingbot local source patterns under `/home/cys/projects/hummingbot/hummingbot/strategy_v2/controllers/` and identify:
- directional controller base usage
- config shape expectations
- processed_data feature expectations
- executor action emission shape

**Step 2: Write a short note**

Capture the minimum structural expectations for our Chan controller so the implementation stays aligned to Hummingbot-native patterns.

**Step 3: Commit**

```bash
git add docs/plans/strategyv2-controller-notes.md
git commit -m "docs: add strategy_v2 controller integration notes"
```

---

### Task 2: Add `hb_strategy_v2/chan_controller_config.py`

**Files:**
- Create: `src/hummingbot_chan/hb_strategy_v2/chan_controller_config.py`
- Test: `tests/hb_strategy_v2/test_chan_controller_config.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


def test_chan_controller_config_stores_connector_and_pair():
    cfg = ChanControllerConfig(
        controller_name="chan_controller",
        controller_type="directional_trading",
        connector_name="okx_perpetual",
        trading_pair="BTC-USDT",
    )
    assert cfg.connector_name == "okx_perpetual"
    assert cfg.trading_pair == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_strategy_v2/test_chan_controller_config.py -q`
Expected: FAIL because config file does not exist yet

**Step 3: Write minimal implementation**

Create a config object compatible with Hummingbot `strategy_v2` expectations while also carrying Chan-specific fields such as:
- `min_bars`
- `max_adds`
- `min_bars_between_adds`

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_strategy_v2/test_chan_controller_config.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_strategy_v2/chan_controller_config.py tests/hb_strategy_v2/test_chan_controller_config.py
git commit -m "feat: add chan strategy_v2 controller config"
```

---

### Task 3: Add `hb_strategy_v2/chan_controller.py`

**Files:**
- Create: `src/hummingbot_chan/hb_strategy_v2/chan_controller.py`
- Test: `tests/hb_strategy_v2/test_chan_controller.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_strategy_v2.chan_controller import ChanController
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


def test_chan_controller_initializes_with_config_and_provider(dummy_market_data_provider):
    cfg = ChanControllerConfig(
        controller_name="chan_controller",
        controller_type="directional_trading",
        connector_name="okx_perpetual",
        trading_pair="BTC-USDT",
    )
    controller = ChanController(config=cfg, market_data_provider=dummy_market_data_provider, actions_queue=None)
    assert controller.config.trading_pair == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_strategy_v2/test_chan_controller.py -q`
Expected: FAIL because controller file does not exist yet

**Step 3: Write minimal implementation**

Create a controller that:
- accepts Hummingbot-style config + market_data_provider,
- wraps `ChanSignalProvider`,
- prepares/updates `processed_data`,
- stays as thin as possible.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_strategy_v2/test_chan_controller.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_strategy_v2/chan_controller.py tests/hb_strategy_v2/test_chan_controller.py
git commit -m "feat: add chan strategy_v2 controller"
```

---

### Task 4: Implement `update_processed_data()` to expose Chan features/signal output

**Files:**
- Modify: `src/hummingbot_chan/hb_strategy_v2/chan_controller.py`
- Test: `tests/hb_strategy_v2/test_chan_controller.py`

**Step 1: Write the failing test**

Add a test showing that `update_processed_data()` populates controller `processed_data` with enough information for the backtesting engine path to proceed.

At minimum verify:
- a `features` DataFrame or equivalent exists
- directional signal information is exposed in a deterministic way

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_strategy_v2/test_chan_controller.py -q`
Expected: FAIL until processed_data update path is implemented

**Step 3: Write minimal implementation**

Use the market data provider’s candle data to:
- construct the DataFrame needed by `ChanSignalProvider`
- compute current signal / direction
- populate `processed_data` in a shape compatible with backtesting expectations

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_strategy_v2/test_chan_controller.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_strategy_v2/chan_controller.py tests/hb_strategy_v2/test_chan_controller.py
git commit -m "feat: add processed data update path for chan controller"
```

---

### Task 5: Add backtesting-engine integration harness test

**Files:**
- Create: `tests/hb_strategy_v2/test_chan_controller_backtest_integration.py`

**Step 1: Write the failing test**

Add a test harness that proves the controller/config can be wired into a minimal `BacktestingEngineBase`-style flow.
This may use a small subclass, fixture, or monkeypatched engine environment if full direct integration is too heavy initially.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_strategy_v2/test_chan_controller_backtest_integration.py -q`
Expected: FAIL until harness/controller path is wired

**Step 3: Write minimal implementation**

Build the smallest viable integration proving that:
- controller config is accepted
- controller is instantiated
- `update_processed_data()` works
- a `run_backtesting()`-style call can progress through the path

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_strategy_v2/test_chan_controller_backtest_integration.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_strategy_v2/test_chan_controller_backtest_integration.py
git commit -m "test: add strategy_v2 backtesting integration harness for chan controller"
```

---

### Task 6: Add a minimal one-symbol end-to-end native backtesting example

**Files:**
- Modify: `README.md`
- Optionally create: `tests/hb_strategy_v2/test_manual_controller_example.py`

**Step 1: Write the failing test or example expectation**

Add a minimal example or smoke test showing how to instantiate:
- `ChanControllerConfig`
- `ChanController`
- backtesting harness

for a single symbol and interval.

**Step 2: Run test to verify it fails or exposes ambiguity**

Run: `pytest tests/hb_strategy_v2/test_manual_controller_example.py -q`
Expected: FAIL if you choose test mode and the example path is not yet stable

**Step 3: Write minimal implementation**

Add a concise usage example documenting the strategy_v2-native integration path.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_strategy_v2/test_manual_controller_example.py -q`
Expected: PASS (if test added)

**Step 5: Commit**

```bash
git add README.md tests/hb_strategy_v2/test_manual_controller_example.py
git commit -m "docs: add strategy_v2 chan controller usage example"
```

---

### Task 7: Run full verification

**Step 1: Run full suite**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 2: Commit final cleanup if needed**

```bash
git add .
git commit -m "refactor: finalize chan strategy_v2 controller integration milestone"
```

---

## Final Verification Checklist

Before claiming this milestone is complete, verify with fresh evidence that:
- Chan controller config exists,
- Chan controller exists,
- processed_data update path works,
- a `BacktestingEngineBase`-style integration harness can run,
- a minimal strategy_v2-native example is documented or tested,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
