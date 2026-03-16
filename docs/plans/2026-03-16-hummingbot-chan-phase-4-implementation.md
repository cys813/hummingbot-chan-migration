# Hummingbot Chan Phase 4 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the phase-4 paper/live connector binding architecture so the repository can exercise real Hummingbot perpetual connector interfaces through the existing adapter, sync, event, and controller boundaries while keeping live-risk exposure tightly controlled.

**Architecture:** Extend the validated simulated lifecycle architecture by adding a real Hummingbot perpetual adapter binding, event translation, runtime binding, and trading mode policy. The first milestone is paper/sandbox-style connector binding that preserves controller safety gates and reverse-signal close-only semantics.

**Tech Stack:** Python, pytest, dataclasses/enums, Hummingbot connector abstractions, adapter bindings, event translation, paper/sandbox mode policies

---

### Task 1: Add trading mode policy types

**Files:**
- Create: `src/hummingbot_chan/strategy/mode.py`
- Test: `tests/strategy/test_mode.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.strategy.mode import TradingMode


def test_trading_mode_contains_simulated_paper_live():
    assert TradingMode.SIMULATED.value == "SIMULATED"
    assert TradingMode.PAPER.value == "PAPER"
    assert TradingMode.LIVE.value == "LIVE"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_mode.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Define `TradingMode` enum and keep it small: `SIMULATED`, `PAPER`, `LIVE`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_mode.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/mode.py tests/strategy/test_mode.py
git commit -m "feat: add trading mode policy enum"
```

---

### Task 2: Add real Hummingbot perpetual adapter binding skeleton

**Files:**
- Create: `src/hummingbot_chan/connectors/hummingbot_perp_adapter.py`
- Test: `tests/connectors/test_hummingbot_perp_adapter.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.hummingbot_perp_adapter import HummingbotPerpAdapter


class DummyConnector:
    pass


def test_hummingbot_perp_adapter_wraps_connector_instance():
    adapter = HummingbotPerpAdapter(connector=DummyConnector(), symbol="BTC-USDT")
    assert adapter.symbol == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_hummingbot_perp_adapter.py -q`
Expected: FAIL because file/class does not exist yet

**Step 3: Write minimal implementation**

Create a thin real-adapter skeleton that:
- accepts a connector instance,
- implements the `PerpAdapter` contract,
- exposes normalization hooks,
- remains testable without a real live connector.

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_hummingbot_perp_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/hummingbot_perp_adapter.py tests/connectors/test_hummingbot_perp_adapter.py
git commit -m "feat: add hummingbot perpetual adapter skeleton"
```

---

### Task 3: Add event translator from connector callbacks to canonical events

**Files:**
- Create: `src/hummingbot_chan/events/translator.py`
- Test: `tests/events/test_translator.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.events.translator import EventTranslator
from hummingbot_chan.events.types import EventType


def test_translator_maps_fill_like_payload_to_order_filled_event():
    translator = EventTranslator()
    event = translator.translate({"type": "filled", "order_id": "abc"})
    assert event.type == EventType.ORDER_FILLED
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/events/test_translator.py -q`
Expected: FAIL because translator does not exist yet

**Step 3: Write minimal implementation**

Implement a simple translator that maps connector-like payloads into canonical local events.
Keep mappings explicit and deterministic.

**Step 4: Run test to verify it passes**

Run: `pytest tests/events/test_translator.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/events/translator.py tests/events/test_translator.py
git commit -m "feat: add connector event translator"
```

---

### Task 4: Add runtime binding layer for connector + handlers + adapter wiring

**Files:**
- Create: `src/hummingbot_chan/strategy/runtime_binding.py`
- Test: `tests/strategy/test_runtime_binding.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.strategy.runtime_binding import RuntimeBinding
from hummingbot_chan.strategy.mode import TradingMode


def test_runtime_binding_keeps_mode_and_symbol():
    binding = RuntimeBinding(symbol="BTC-USDT", mode=TradingMode.PAPER)
    assert binding.symbol == "BTC-USDT"
    assert binding.mode == TradingMode.PAPER
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_runtime_binding.py -q`
Expected: FAIL because binding file does not exist yet

**Step 3: Write minimal implementation**

Create a runtime binding object responsible for:
- holding mode,
- holding connector/adapter references,
- storing event translator / handler references,
- supporting later strategy wiring.

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_runtime_binding.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/runtime_binding.py tests/strategy/test_runtime_binding.py
git commit -m "feat: add runtime binding layer"
```

---

### Task 5: Extend runtime and state models for connector-aware visibility

**Files:**
- Modify: `src/hummingbot_chan/state/models.py`
- Test: `tests/state/test_models.py`

**Step 1: Write the failing test**

Add tests for fields like:
- `StrategyRuntimeState.connector_name`
- `StrategyRuntimeState.trading_mode`
- `StrategyRuntimeState.exchange_ready`
- `StrategyRuntimeState.last_connector_error`

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_models.py -q`
Expected: FAIL on missing fields

**Step 3: Write minimal implementation**

Add only the connector-visibility fields needed by paper-mode tests and runtime binding.

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/models.py tests/state/test_models.py
git commit -m "feat: extend runtime state for connector-aware visibility"
```

---

### Task 6: Extend controller for paper-mode connector gating

**Files:**
- Modify: `src/hummingbot_chan/strategy/controller.py`
- Modify: `src/hummingbot_chan/strategy/result.py`
- Test: `tests/strategy/test_controller.py`

**Step 1: Write the failing test**

Add controller tests covering:
- paper mode with healthy connector allows progression,
- unhealthy connector blocks action,
- pending confirmation still blocks even in paper mode,
- reverse close-only behavior remains intact.

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: FAIL before paper-mode integration logic exists

**Step 3: Write minimal implementation**

Update controller to work with:
- runtime mode,
- connector-aware runtime state,
- existing safety gates.

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/controller.py src/hummingbot_chan/strategy/result.py tests/strategy/test_controller.py
git commit -m "feat: add paper-mode connector gating to controller"
```

---

### Task 7: Add adapter normalization and submission tests

**Files:**
- Modify: `tests/connectors/test_hummingbot_perp_adapter.py`

**Step 1: Write the failing test**

Add tests covering:
- position normalization from dummy connector payloads,
- order normalization from dummy connector payloads,
- submission result mapping into local `ExchangeOrder`.

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_hummingbot_perp_adapter.py -q`
Expected: FAIL until normalization helpers exist

**Step 3: Write minimal implementation**

Add adapter normalization helpers and deterministic dummy-connector test support.

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_hummingbot_perp_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/hummingbot_perp_adapter.py tests/connectors/test_hummingbot_perp_adapter.py
git commit -m "feat: add hummingbot adapter normalization helpers"
```

---

### Task 8: Add paper-mode event translation integration test

**Files:**
- Modify: `tests/events/test_translator.py`
- Modify: `tests/integration/test_pipeline.py`

**Step 1: Write the failing test**

Add an integration-lite scenario where:
- connector-like fill payload is translated,
- handler/runtime state updates,
- controller sees the resulting state progression correctly.

**Step 2: Run test to verify it fails**

Run: `pytest tests/events/test_translator.py tests/integration/test_pipeline.py -q`
Expected: FAIL before translation flow is connected clearly enough

**Step 3: Write minimal implementation**

Connect translator + existing event/state flow to make the scenario pass.

**Step 4: Run test to verify it passes**

Run: `pytest tests/events/test_translator.py tests/integration/test_pipeline.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/events/test_translator.py tests/integration/test_pipeline.py
git commit -m "test: add paper-mode event translation integration coverage"
```

---

### Task 9: Add paper-mode reverse close-only integration test

**Files:**
- Create: `tests/integration/test_paper_mode_close_only.py`

**Step 1: Write the failing test**

Add a paper-mode integration test covering:
1. runtime mode is PAPER,
2. connector reports healthy,
3. current confirmed position is long,
4. short signal arrives,
5. controller submits close-only,
6. translated fill event + sync confirms flat,
7. no immediate short open occurs in the same progression.

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_paper_mode_close_only.py -q`
Expected: FAIL until paper-mode runtime/binding flow is complete

**Step 3: Write minimal implementation**

Use runtime binding + adapter + translator + handler plumbing to make this pass deterministically.

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_paper_mode_close_only.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_paper_mode_close_only.py
git commit -m "test: add paper-mode reverse close-only integration flow"
```

---

### Task 10: Update README and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- trading modes,
- real Hummingbot adapter skeleton,
- event translation layer,
- runtime binding role,
- current scope: paper/sandbox-first, not production-live-ready.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for phase 4 paper/live binding architecture"
```

---

## Final Verification Checklist

Before claiming phase 4 is complete, verify with fresh evidence that:
- `TradingMode` exists and is used coherently,
- real Hummingbot adapter skeleton exists and normalizes connector-like payloads,
- connector callbacks can be translated into canonical local events,
- runtime binding layer exists and wires mode/adapter/event concepts cleanly,
- controller preserves pending-confirmation and reverse close-only safety in paper mode,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures
