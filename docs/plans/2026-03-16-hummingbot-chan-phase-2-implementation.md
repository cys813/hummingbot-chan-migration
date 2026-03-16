# Hummingbot Chan Phase 2 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the phase-2 exchange-aware architecture for the Hummingbot Chan migration repository, adding perpetual connector abstractions, synchronized exchange state handling, event-aware runtime transitions, and a stable path toward future Chan signal integration.

**Architecture:** Build incrementally on the validated phase-1.5 scaffold by introducing connector adapters, sync services, event models, and exchange-aware controller gating. Keep the implementation local-testable and mock-driven first; do not bind to a live exchange in this phase.

**Tech Stack:** Python, pytest, dataclasses, enums, mock connector adapters, Hummingbot-facing strategy adapters

---

### Task 1: Add connector adapter models

**Files:**
- Create: `src/hummingbot_chan/connectors/models.py`
- Test: `tests/connectors/test_models.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.models import ConnectorStatus, ExchangePosition, ExchangeOrder


def test_exchange_position_defaults():
    position = ExchangePosition(symbol="BTC-USDT")
    assert position.symbol == "BTC-USDT"
    assert position.side == "FLAT"
    assert position.size == 0.0
    assert position.is_synced is False
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_models.py -q`
Expected: FAIL with `ModuleNotFoundError` or missing symbol definitions

**Step 3: Write minimal implementation**

Create normalized connector-facing dataclasses/enums for:
- `ConnectorStatus`
- `ExchangePosition`
- `ExchangeOrder`
- `ConnectorHealth`

Include only fields needed by phase 2 tests.

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/models.py tests/connectors/test_models.py
git commit -m "feat: add connector adapter models"
```

---

### Task 2: Add perpetual adapter contract and mock adapter

**Files:**
- Create: `src/hummingbot_chan/connectors/perp_adapter.py`
- Create: `src/hummingbot_chan/connectors/mock_perp_adapter.py`
- Test: `tests/connectors/test_mock_perp_adapter.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter


def test_mock_adapter_returns_default_position():
    adapter = MockPerpAdapter(symbol="BTC-USDT")
    position = adapter.fetch_position()
    assert position.symbol == "BTC-USDT"
    assert position.side == "FLAT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/connectors/test_mock_perp_adapter.py -q`
Expected: FAIL because adapter classes do not exist yet

**Step 3: Write minimal implementation**

Add:
- abstract or protocol-like perpetual adapter contract
- mock adapter implementation with deterministic position/order snapshots
- simple connector health/status methods

**Step 4: Run test to verify it passes**

Run: `pytest tests/connectors/test_mock_perp_adapter.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/connectors/perp_adapter.py src/hummingbot_chan/connectors/mock_perp_adapter.py tests/connectors/test_mock_perp_adapter.py
git commit -m "feat: add perpetual adapter contract and mock adapter"
```

---

### Task 3: Extend state models for exchange-aware tracking

**Files:**
- Modify: `src/hummingbot_chan/state/models.py`
- Test: `tests/state/test_models.py`

**Step 1: Write the failing test**

Add test coverage for fields such as:
- `PositionState.is_synced`
- `PositionState.source`
- `OrderState.awaiting_exchange_confirmation`
- `StrategyRuntimeState.connector_status`
- `StrategyRuntimeState.sync_stale`

Example:

```python
from hummingbot_chan.state.models import PositionState


def test_position_state_supports_sync_metadata():
    state = PositionState(symbol="BTC-USDT")
    assert state.is_synced is False
    assert state.source == "unknown"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_models.py -q`
Expected: FAIL on missing fields

**Step 3: Write minimal implementation**

Extend existing dataclasses with only the exchange-aware metadata needed for phase 2.

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/models.py tests/state/test_models.py
git commit -m "feat: extend state models for exchange-aware tracking"
```

---

### Task 4: Add position sync service

**Files:**
- Create: `src/hummingbot_chan/sync/position_sync.py`
- Test: `tests/sync/test_position_sync.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.sync.position_sync import PositionSyncService


def test_position_sync_updates_store_from_adapter():
    adapter = MockPerpAdapter(symbol="BTC-USDT")
    store = StateStore()
    service = PositionSyncService(adapter=adapter, store=store)

    service.sync()
    position_state = store.get_position_state()

    assert position_state.symbol == "BTC-USDT"
    assert position_state.is_synced is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/sync/test_position_sync.py -q`
Expected: FAIL because service does not exist yet

**Step 3: Write minimal implementation**

Implement sync service that:
- fetches normalized exchange position from adapter
- maps it into local `PositionState`
- updates runtime sync metadata

**Step 4: Run test to verify it passes**

Run: `pytest tests/sync/test_position_sync.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/sync/position_sync.py tests/sync/test_position_sync.py
git commit -m "feat: add position sync service"
```

---

### Task 5: Add order sync service

**Files:**
- Create: `src/hummingbot_chan/sync/order_sync.py`
- Test: `tests/sync/test_order_sync.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.sync.order_sync import OrderSyncService


def test_order_sync_updates_order_state():
    adapter = MockPerpAdapter(symbol="BTC-USDT")
    store = StateStore()
    service = OrderSyncService(adapter=adapter, store=store)

    service.sync()
    order_state = store.get_order_state()

    assert order_state is not None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/sync/test_order_sync.py -q`
Expected: FAIL because service does not exist yet

**Step 3: Write minimal implementation**

Implement order sync that:
- fetches in-flight / current order snapshot from adapter
- updates local `OrderState`
- marks confirmation flags appropriately

**Step 4: Run test to verify it passes**

Run: `pytest tests/sync/test_order_sync.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/sync/order_sync.py tests/sync/test_order_sync.py
git commit -m "feat: add order sync service"
```

---

### Task 6: Add event types and simple event handling

**Files:**
- Create: `src/hummingbot_chan/events/types.py`
- Create: `src/hummingbot_chan/events/handlers.py`
- Test: `tests/events/test_handlers.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.events.types import EventType, StrategyEvent


def test_strategy_event_wraps_event_type():
    event = StrategyEvent(type=EventType.POSITION_SYNCED)
    assert event.type == EventType.POSITION_SYNCED
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/events/test_handlers.py -q`
Expected: FAIL because event files do not exist

**Step 3: Write minimal implementation**

Add:
- event enum
- strategy event dataclass
- basic handler utilities to update runtime/order state for sync/fill/cancel-like events

**Step 4: Run test to verify it passes**

Run: `pytest tests/events/test_handlers.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/events/types.py src/hummingbot_chan/events/handlers.py tests/events/test_handlers.py
git commit -m "feat: add exchange event types and handlers"
```

---

### Task 7: Upgrade executor to return structured submission results

**Files:**
- Create: `src/hummingbot_chan/execution/result.py`
- Modify: `src/hummingbot_chan/execution/executor.py`
- Test: `tests/execution/test_executor.py`

**Step 1: Write the failing test**

Add a test verifying execution returns a structured result object, not only raw dict intent.

Example:

```python
from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.execution.result import ExecutionResult


def test_executor_returns_execution_result():
    # instantiate existing executor dependencies
    result = ...
    assert isinstance(result, ExecutionResult)
    assert result.submitted is False
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/execution/test_executor.py -q`
Expected: FAIL on old return contract

**Step 3: Write minimal implementation**

- add `ExecutionResult`
- keep order intent available inside result
- avoid breaking existing responsibilities more than necessary

**Step 4: Run test to verify it passes**

Run: `pytest tests/execution/test_executor.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/execution/result.py src/hummingbot_chan/execution/executor.py tests/execution/test_executor.py
git commit -m "feat: add structured execution results"
```

---

### Task 8: Upgrade controller to require synchronized state

**Files:**
- Modify: `src/hummingbot_chan/strategy/controller.py`
- Modify: `src/hummingbot_chan/decision/context.py`
- Modify: `src/hummingbot_chan/strategy/result.py`
- Test: `tests/strategy/test_controller.py`

**Step 1: Write the failing test**

Add controller tests such as:
- no action when connector unavailable
- no action when position not synced
- reverse signal with synced long position resolves to `CLOSE_LONG`

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: FAIL because controller does not yet gate on sync/connector health

**Step 3: Write minimal implementation**

Update controller to:
- build `DecisionContext` from synchronized state
- block decisions when state is stale or connector unavailable
- return structured no-action reasons

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_controller.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/controller.py src/hummingbot_chan/decision/context.py src/hummingbot_chan/strategy/result.py tests/strategy/test_controller.py
git commit -m "feat: gate controller on synchronized exchange state"
```

---

### Task 9: Add integration tests for sync-aware reverse-signal flow

**Files:**
- Modify: `tests/integration/test_pipeline.py`

**Step 1: Write the failing test**

Add an integration-lite test covering:
- synced long exchange position
- short signal arrives
- action resolves to `CLOSE_LONG`
- execution result indicates reduce-only close intent
- no immediate short open occurs

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_pipeline.py -q`
Expected: FAIL before controller/sync integration is complete

**Step 3: Write minimal implementation**

Adjust existing integration test plumbing to use:
- mock adapter
- sync services
- controller gating
- structured execution result

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_pipeline.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_pipeline.py
git commit -m "test: add sync-aware reverse-signal integration coverage"
```

---

### Task 10: Run full verification and update README

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- exchange-aware phase-2 architecture
- mock adapter usage
- sync layer responsibilities
- event layer purpose
- current limitations (still no live connector binding)

**Step 2: Run full verification**

Run: `cd /home/cys/projects/hummingbot-chan-migration && pytest -q`
Expected: full suite passes

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for phase 2 exchange-aware architecture"
```

---

## Final Verification Checklist

Before claiming phase 2 is complete, verify all of these with fresh evidence:
- connector models and mock adapter exist
- sync services update local state from adapter snapshots
- runtime can represent connector unavailable / stale sync states
- controller blocks actions on unsynced or unhealthy exchange state
- reverse-signal close-only behavior still holds under synced position flow
- executor returns structured submission results
- full repo test suite passes from repo root

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures
