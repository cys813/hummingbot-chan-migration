# Hummingbot Chan Phase 2 Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the phase-2 architecture for integrating real perpetual connector semantics into the Hummingbot Chan migration repository, including position synchronization, exchange-facing lifecycle events, and a stable adapter boundary for future Chan signal integration.

**Architecture:** Build on the validated phase-1.5 scaffold by connecting the strategy runtime to real perpetual exchange state without collapsing the internal boundaries. Phase 2 introduces connector-aware position/order/event synchronization, explicit exchange-state handling, and a clean adapter seam between Hummingbot execution flow and future Chan-derived signal providers.

**Tech Stack:** Python, pytest, Hummingbot perpetual connector abstractions, event-driven state coordination, dataclasses/enums

---

## 1. Why Phase 2 Exists

Phase 1 and phase 1.5 established a clean internal skeleton:
- explicit action types,
- `DecisionContext`,
- `ExecutionGuard`,
- `StrategyController`,
- testable decision and execution layers.

However, the system is still effectively a local simulation shell. It does not yet model the hard part of perpetual trading integration:
- synchronizing local state with exchange state,
- reacting to fills/cancels/order updates,
- recovering from reconnects,
- ensuring the strategy does not act on stale or assumed positions,
- maintaining a future-safe boundary for Chan signal integration.

Phase 2 exists to make the architecture **exchange-aware** without prematurely embedding the real Chan engine.

---

## 2. Phase 2 Goals

### Primary goals
- Introduce connector-facing interfaces for perpetual trading
- Add position synchronization between local strategy state and exchange state
- Add order lifecycle synchronization hooks
- Model exchange-driven events as first-class runtime inputs
- Ensure strategy decisions are based on synchronized, trustworthy state
- Preserve the current reverse-signal close-only rule
- Keep Chan signal generation stubbed, but make the adapter boundary explicit

### Non-goals
- No direct migration of real Chan structural logic yet
- No multi-symbol orchestration yet
- No advanced portfolio allocator yet
- No persistence/database/event bus beyond what phase 2 strictly needs

---

## 3. Design Principles

### 3.1 Exchange truth beats local assumptions
Local state is useful, but in phase 2 the system must be able to distinguish:
- locally intended state,
- locally observed state,
- exchange-confirmed state.

All trade-critical decisions must eventually anchor to exchange-confirmed position/order state.

### 3.2 Strategy logic must not talk directly to raw connector APIs everywhere
Connector-specific calls should be isolated behind adapter/services. Otherwise Hummingbot-specific details will leak into decision, risk, and state logic.

### 3.3 Event-driven semantics must be explicit
The system should model order created / filled / canceled / rejected / position synced / connector disconnected events as explicit state transitions, not hidden side effects.

### 3.4 Chan integration remains a boundary, not an embedded rewrite
Phase 2 should make future Chan integration easier by improving the signal adapter seam, not by dragging Chan internals into connector code.

---

## 4. New Architectural Layers for Phase 2

## 4.1 Connector Adapter Layer

Introduce a connector-facing abstraction that shields the rest of the repo from raw Hummingbot perpetual connector semantics.

### Responsibilities
- query current exchange position
- query in-flight / recent orders
- submit open/close orders
- normalize exchange order/position payloads into local models
- expose connector availability/health state

### Suggested files
- `src/hummingbot_chan/connectors/perp_adapter.py`
- `src/hummingbot_chan/connectors/models.py`
- `src/hummingbot_chan/connectors/mock_perp_adapter.py`

### Why this matters
Without this layer, the strategy/controller will become tightly coupled to connector method names and event shapes.

---

## 4.2 Sync Layer

Introduce services specifically responsible for synchronizing exchange truth into local state.

### Responsibilities
- refresh position state from exchange
- refresh or reconcile in-flight orders
- mark runtime as stale when sync fails
- update timestamps and source-of-truth metadata

### Suggested files
- `src/hummingbot_chan/sync/position_sync.py`
- `src/hummingbot_chan/sync/order_sync.py`
- `src/hummingbot_chan/sync/reconcile.py`

### Key distinction
Decision logic should not fetch exchange state directly. It should consume synchronized state prepared by sync services.

---

## 4.3 Event Handling Layer

Connector and exchange events should enter the system through a small event boundary.

### Event examples
- `ORDER_CREATED`
- `ORDER_FILLED`
- `ORDER_CANCELED`
- `ORDER_REJECTED`
- `POSITION_SYNCED`
- `CONNECTOR_DISCONNECTED`
- `CONNECTOR_RESTORED`

### Suggested files
- `src/hummingbot_chan/events/types.py`
- `src/hummingbot_chan/events/handlers.py`

### Why this matters
This prevents connector callbacks from mutating arbitrary state directly inside strategy methods.

---

## 5. State Model Evolution

Phase 2 should deepen state expressiveness to support exchange-aware operation.

## 5.1 PositionState
Add fields such as:
- `source` (`exchange`, `local`, `unknown`)
- `last_update_timestamp`
- `is_synced`
- `unrealized_pnl` (optional placeholder)

## 5.2 OrderState
Add fields such as:
- `in_flight_order_id`
- `exchange_order_status`
- `client_order_id`
- `last_order_event`
- `pending_action`
- `awaiting_exchange_confirmation`

## 5.3 StrategyRuntimeState
Add fields such as:
- `connector_status`
- `last_sync_timestamp`
- `sync_stale`
- `last_sync_error`
- `last_event_type`
- `exchange_ready`

### Important rule
The system must be able to represent: “I have a local intention, but exchange truth is not yet synchronized.”

---

## 6. Decision Flow Changes in Phase 2

Phase 1.5 decision flow is still mostly local and synchronous. Phase 2 should tighten this.

## 6.1 Proposed decision prerequisites
Before action resolution, the controller should know:
- connector is available,
- position state is fresh enough,
- order state is reconciled enough,
- no incompatible in-flight action blocks a new decision.

If not, decision outcome should be `NO_ACTION` with a structured reason such as:
- `connector_unavailable`
- `position_not_synced`
- `pending_exchange_confirmation`
- `stale_runtime_state`

## 6.2 DecisionContext expansion
`DecisionContext` should be extended to include:
- synchronized position state,
- synchronized order state,
- connector/runtime health,
- optional most recent exchange event,
- current signal state.

The controller should build this context after sync/reconcile steps.

---

## 7. Execution Semantics in Phase 2

Execution should stop being a pure intent mapper and become connector-aware without losing separation.

## 7.1 Executor responsibilities
- translate `ActionType` into connector order requests
- assign reduce-only semantics correctly
- return structured submission result
- avoid duplicate submissions when exchange state is in-flight

## 7.2 Submission result model
Introduce a structured execution result such as:
- `submitted: bool`
- `client_order_id`
- `exchange_order_id` (if available)
- `status`
- `reason`

### Why this matters
The controller and state layer need more than just an order intent dict once real connector interactions begin.

---

## 8. Reverse-Signal Rule in Phase 2

The product rule remains unchanged:
- reverse signal closes current position only,
- it does not immediately flip.

However, phase 2 must make this exchange-safe.

### Required semantics
If current exchange-confirmed position is long and signal becomes short:
- action resolves to `CLOSE_LONG`,
- executor submits reduce-only close order,
- runtime enters awaiting confirmation state,
- no short open is allowed until close is confirmed and position sync reflects flat state.

The same rule applies symmetrically for short-to-long reversal.

---

## 9. Chan Signal Adapter Boundary

Phase 2 should still keep Chan logic stubbed, but formalize the adapter seam.

### Recommended boundary
The signal provider interface should evolve toward:
- provider returns signal intent only,
- provider does not know connector/order/exchange details,
- provider can later be backed by:
  - stub provider,
  - local simplified adapter,
  - future external Chan engine adapter.

### Suggested file
- `src/hummingbot_chan/signal_engine/provider.py`

Potential future implementations:
- `stub.py`
- `chan_adapter.py`
- `external_signal_bridge.py`

---

## 10. Suggested File Additions for Phase 2

### New directories/files
- `src/hummingbot_chan/connectors/perp_adapter.py`
- `src/hummingbot_chan/connectors/models.py`
- `src/hummingbot_chan/connectors/mock_perp_adapter.py`
- `src/hummingbot_chan/sync/position_sync.py`
- `src/hummingbot_chan/sync/order_sync.py`
- `src/hummingbot_chan/sync/reconcile.py`
- `src/hummingbot_chan/events/types.py`
- `src/hummingbot_chan/events/handlers.py`
- `src/hummingbot_chan/execution/result.py`
- `tests/connectors/`
- `tests/sync/`
- `tests/events/`

### Likely modified files
- `src/hummingbot_chan/strategy/controller.py`
- `src/hummingbot_chan/strategy/result.py`
- `src/hummingbot_chan/execution/executor.py`
- `src/hummingbot_chan/state/models.py`
- `src/hummingbot_chan/state/store.py`
- `src/hummingbot_chan/decision/context.py`
- `src/hummingbot_chan/strategy/chan_perp_strategy.py`

---

## 11. Testing Strategy for Phase 2

Phase 2 tests should remain local and deterministic first.

### Required test categories
1. **Connector adapter tests**
   - normalize exchange position/order payloads
   - handle connector unavailable state

2. **Sync tests**
   - successful position sync updates local state
   - failed sync marks runtime stale
   - stale sync blocks decisioning

3. **Event handling tests**
   - order filled event updates order/position/runtime state
   - cancel/reject events clear pending state correctly

4. **Decision gating tests**
   - no action when connector unavailable
   - no action when position not synced
   - reverse signal resolves to close-only action under synced position

5. **Integration-lite tests**
   - signal + synced position + action + submission result -> expected state transition

### Deferred tests
- real exchange integration tests
- live paper-trade connector validation
- parity tests versus real Chan outputs

---

## 12. Acceptance Criteria

Phase 2 design is satisfied when implementation can achieve all of the following:

- strategy decisions use synchronized exchange-aware state,
- connector-facing calls are isolated behind adapter/services,
- event handling does not leak connector details into decision logic,
- reverse-signal close-only behavior is preserved through actual close-confirmation flow,
- local tests can validate sync and event-driven behavior without requiring a real exchange,
- the repo remains ready for future Chan adapter insertion without major boundary changes.

---

## 13. Recommended Execution Order

### Step 1
Add connector adapter models + mock perpetual adapter

### Step 2
Add position sync + order sync services

### Step 3
Extend runtime/order/position state for exchange truth tracking

### Step 4
Update controller to require synchronized state before decisioning

### Step 5
Add event types + event handling hooks

### Step 6
Upgrade executor to return structured submission results

### Step 7
Strengthen integration tests around sync + close confirmation + reverse-signal holdoff

---

## 14. Recommendation

Do **not** jump straight to a real live connector implementation in a single step. Phase 2 should first establish the exchange-aware abstraction and local sync/event semantics using mocks and adapter contracts.

Once that layer is stable, the repository will be in the right shape for:
- real connector binding,
- paper-trading validation,
- eventual Chan signal adapter integration.
