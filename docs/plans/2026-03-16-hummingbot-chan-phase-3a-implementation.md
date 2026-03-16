# Hummingbot Chan Phase 3A Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the phase-3A paper/simulated perpetual connector lifecycle so the repository can validate event-driven close confirmation, in-flight order handling, and safe reverse-signal close-only behavior before any live connector binding.

**Architecture:** Extend the phase-2 exchange-aware scaffold with a richer simulated perpetual adapter, lifecycle-aware order state, eventful transition handling, and controller gating for pending confirmation. The implementation remains fully local-testable and deterministic.

**Tech Stack:** Python, pytest, dataclasses/enums, simulated connector adapter, event-driven coordination

---

### Task 1: Add lifecycle models for simulated perpetual order progression

**Files:**
- Create: `src/hummingbot_chan/connectors/lifecycle.py`
- Test: `tests/connectors/test_lifecycle.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.lifecycle import OrderLifecycleStatus


def test_order_lifecycle_status_contains_open_and_filled():
    assert OrderLifecycleStatus.OPEN.value == "OPEN"
    assert OrderLifecycleStatus.FILLED.value == "FILLED"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_lifecycle.py -q`
Expected: FAIL because lifecycle file does not exist yet

**Step 3: Write minimal implementation**

Define lifecycle enums/constants for staged simulated order progression, including:
- `PENDING_SUBMIT`
- `OPEN`
- `FILLED`
- `CANCELED`
- `REJECTED`

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_lifecycle.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/lifecycle.py tests/connectors/test_lifecycle.py
git commit -m "feat: add lifecycle models for simulated perpetual orders"
```

---

### Task 2: Add simulated perpetual adapter with in-flight order tracking

**Files:**
- Create: `src/hummingbot_chan/connectors/simulated_perp_adapter.py`
- Test: `tests/connectors/test_simulated_perp_adapter.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.simulated_perp_adapter import SimulatedPerpAdapter


def test_submit_order_creates_in_flight_order():
    adapter = SimulatedPerpAdapter(symbol="BTC-USDT")
    order = adapter.submit_order(symbol="BTC-USDT", side="BUY", amount=1.0)

    assert order.order_id is not None
    assert order.status in {"PENDING_SUBMIT", "OPEN"}
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_simulated_perp_adapter.py -q`
Expected: FAIL because adapter file does not exist yet

**Step 3: Write minimal implementation**

Implement a simulated adapter that:
- tracks a simulated exchange position snapshot,
- tracks in-flight orders,
- returns deterministic ids,
- creates staged order states,
- supports later fill/cancel/reject transitions.

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_simulated_perp_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/simulated_perp_adapter.py tests/connectors/test_simulated_perp_adapter.py
git commit -m "feat: add simulated perpetual adapter with in-flight tracking"
```

---

### Task 3: Extend connector models for lifecycle-aware order state

**Files:**
- Modify: `src/hummingbot_chan/connectors/models.py`
- Test: `tests/connectors/test_models.py`

**Step 1: Write the failing test**

Add test coverage ensuring `ExchangeOrder` can represent:
- lifecycle status,
- client order id,
- exchange order id,
- reduce-only intent.

Example:

```python
from hummingbot_chan.connectors.models import ExchangeOrder


def test_exchange_order_supports_lifecycle_fields():
    order = ExchangeOrder(order_id="1", symbol="BTC-USDT", side="BUY", amount=1.0)
    assert order.status is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_models.py -q`
Expected: FAIL on missing fields or assumptions

**Step 3: Write minimal implementation**

Extend connector models only as needed for simulated lifecycle tests.

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/models.py tests/connectors/test_models.py
git commit -m "feat: extend connector models for lifecycle-aware orders"
```

---

### Task 4: Extend event types and handlers for fill/cancel/reject flows

**Files:**
- Modify: `src/hummingbot_chan/events/types.py`
- Modify: `src/hummingbot_chan/events/handlers.py`
- Test: `tests/events/test_lifecycle_events.py`

**Step 1: Write the failing test**

Add tests for event types such as:
- `ORDER_OPENED`
- `ORDER_FILLED`
- `ORDER_CANCELED`
- `ORDER_REJECTED`

And verify handler callbacks receive them deterministically.

**Step 2: Run test to verify it fails**

Run: `pytest tests/events/test_lifecycle_events.py -q`
Expected: FAIL because lifecycle event coverage does not exist yet

**Step 3: Write minimal implementation**

Extend event model + handler flow so lifecycle events can be emitted/consumed consistently.

**Step 4: Run test to verify it passes**

Run: `pytest tests/events/test_lifecycle_events.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/events/types.py src/hummingbot_chan/events/handlers.py tests/events/test_lifecycle_events.py
git commit -m "feat: add lifecycle event support for simulated execution"
```

---

### Task 5: Extend state models for awaiting-confirmation flow

**Files:**
- Modify: `src/hummingbot_chan/state/models.py`
- Test: `tests/state/test_models.py`

**Step 1: Write the failing test**

Add tests for fields such as:
- `OrderState.awaiting_exchange_confirmation`
- `OrderState.order_status`
- `OrderState.client_order_id`
- `StrategyRuntimeState.awaiting_position_sync`

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_models.py -q`
Expected: FAIL on new lifecycle-aware state expectations

**Step 3: Write minimal implementation**

Extend local state models for staged execution lifecycle tracking.

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/models.py tests/state/test_models.py
git commit -m "feat: add awaiting-confirmation state fields"
```

---

### Task 6: Upgrade executor to submit staged orders, not implicit fills

**Files:**
- Modify: `src/hummingbot_chan/execution/executor.py`
- Modify: `src/hummingbot_chan/execution/result.py`
- Test: `tests/execution/test_executor.py`

**Step 1: Write the failing test**

Add tests verifying that executor submission:
- returns structured submission result,
- preserves initial order lifecycle status,
- does not imply fill completion.

**Step 2: Run test to verify it fails**

Run: `pytest tests/execution/test_executor.py -q`
Expected: FAIL under old assumptions

**Step 3: Write minimal implementation**

Update executor so it can submit through the simulated adapter path and return staged results.

**Step 4: Run test to verify it passes**

Run: `pytest tests/execution/test_executor.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/execution/executor.py src/hummingbot_chan/execution/result.py tests/execution/test_executor.py
git commit -m "feat: return staged execution submissions"
```

---

### Task 7: Upgrade controller gating for pending confirmation

**Files:**
- Modify: `src/hummingbot_chan/strategy/controller.py`
- Modify: `src/hummingbot_chan/strategy/result.py`
- Test: `tests/strategy/test_controller.py`

**Step 1: Write the failing test**

Add controller tests for:
- blocking new open action when `awaiting_exchange_confirmation=True`
- preserving reverse close-only flow while pending close exists
- allowing future action only after confirmation clears

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: FAIL before lifecycle-aware gating exists

**Step 3: Write minimal implementation**

Update controller to:
- inspect pending confirmation state,
- block incompatible actions,
- record lifecycle-aware decision reasons.

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/controller.py src/hummingbot_chan/strategy/result.py tests/strategy/test_controller.py
git commit -m "feat: gate controller on awaiting exchange confirmation"
```

---

### Task 8: Add sync/event integration for fill confirmation

**Files:**
- Modify: `src/hummingbot_chan/sync/order_sync.py`
- Modify: `src/hummingbot_chan/sync/position_sync.py`
- Test: `tests/sync/test_order_sync.py`
- Test: `tests/sync/test_position_sync.py`

**Step 1: Write the failing test**

Add tests showing:
- a filled close order clears pending confirmation,
- a synced flat position clears the block for future actions.

**Step 2: Run test to verify it fails**

Run: `pytest tests/sync/test_order_sync.py tests/sync/test_position_sync.py -q`
Expected: FAIL because lifecycle-aware reconciliation is not complete yet

**Step 3: Write minimal implementation**

Update sync services so they can reconcile staged order lifecycle and exchange position confirmation into local state.

**Step 4: Run test to verify it passes**

Run: `pytest tests/sync/test_order_sync.py tests/sync/test_position_sync.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/sync/order_sync.py src/hummingbot_chan/sync/position_sync.py tests/sync/test_order_sync.py tests/sync/test_position_sync.py
git commit -m "feat: reconcile fill confirmation through sync services"
```

---

### Task 9: Add integration test for reverse-signal close confirmation flow

**Files:**
- Create: `tests/integration/test_close_confirmation_flow.py`
- Modify: `tests/integration/test_pipeline.py`

**Step 1: Write the failing test**

Add integration flow covering:
1. synced long position,
2. short signal arrives,
3. controller submits `CLOSE_LONG`,
4. state enters awaiting confirmation,
5. no short open allowed while pending,
6. fill event + position sync produces flat state,
7. later cycle may open short if signal still applies.

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_close_confirmation_flow.py -q`
Expected: FAIL until lifecycle flow is fully implemented

**Step 3: Write minimal implementation**

Use simulated adapter + sync/event plumbing to make the flow pass deterministically.

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_close_confirmation_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_close_confirmation_flow.py tests/integration/test_pipeline.py
git commit -m "test: add reverse-signal close confirmation integration flow"
```

---

### Task 10: Full verification and README update

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- simulated perpetual connector lifecycle
- pending confirmation semantics
- event-driven close confirmation flow
- current boundary: still not live exchange binding

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for phase 3a simulated lifecycle"
```

---

## Final Verification Checklist

Before claiming phase 3A is complete, verify all of the following with fresh evidence:
- simulated perpetual adapter supports in-flight order creation
- lifecycle events include fill/cancel/reject transitions
- local state can represent awaiting confirmation
- executor no longer implies immediate fill completion
- controller blocks incompatible actions while confirmation is pending
- reverse-signal close-only survives staged close confirmation flow
- full test suite passes from repo root

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures
