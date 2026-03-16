# Hummingbot Chan Phase 3A Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the phase-3A architecture for binding the migration sandbox to a paper/simulated perpetual connector flow, validating event-driven order and position lifecycle semantics before introducing any live connector dependency or Chan engine integration.

**Architecture:** Extend the phase-2 exchange-aware mock-driven architecture into a paper-trading connector path that behaves much closer to a real perpetual connector. The focus is on lifecycle fidelity: submission, in-flight state, fill/cancel transitions, position confirmation, and safe reverse-signal close-only handling through event-driven state transitions.

**Tech Stack:** Python, pytest, dataclasses/enums, simulated connector adapters, event-driven controller/state coordination, Hummingbot-aligned perpetual lifecycle abstractions

---

## 1. Why Phase 3A Exists

Phase 2 gave the repository an exchange-aware architecture with:
- connector adapter contracts,
- sync services,
- event types,
- controller gating on synchronized state,
- mock-driven tests.

But phase 2 still does not simulate the operational behavior that actually matters before live integration:
- an order becoming in-flight,
- delayed confirmation,
- fills changing the exchange position,
- cancels/rejections affecting pending state,
- reverse close-only waiting for confirmed flat state before allowing further action.

Phase 3A exists to validate the **paper/simulated perpetual lifecycle** so that later live connector binding is much less risky.

---

## 2. Phase 3A Goals

### Primary goals
- Introduce a simulated perpetual connector flow with eventful lifecycle behavior
- Model in-flight order state transitions instead of immediate one-step execution
- Validate position confirmation after fills
- Enforce reverse-signal close-only across multi-step lifecycle transitions
- Strengthen controller gating around awaiting exchange confirmation
- Provide paper-trade style test coverage without using a live exchange

### Non-goals
- No live exchange API binding yet
- No real Chan structural engine integration yet
- No multi-symbol orchestration yet
- No advanced funding/risk modeling yet

---

## 3. Design Principles

### 3.1 Simulated lifecycle should be realistic enough to reveal design flaws
The connector simulator should not instantly flatten all semantics into one-step success. It must preserve enough delay/staging to test:
- pending open/close,
- partial or full lifecycle transitions,
- event-driven confirmation.

### 3.2 Exchange confirmation gates strategy actions
A local decision to close is not the same as an exchange-confirmed flat position. The architecture must represent and respect that difference.

### 3.3 Reverse-signal safety remains non-negotiable
If long receives short signal:
- submit close-long,
- wait for order/fill/position confirmation,
- do not open short until a future confirmed-flat cycle.

### 3.4 Phase 3A must prepare, not pre-empt, live connector binding
The simulator should use the same conceptual adapter interface that a real Hummingbot perpetual connector would eventually satisfy.

---

## 4. New Capabilities Introduced in Phase 3A

## 4.1 Paper / simulated perpetual adapter

Add a richer simulated adapter that can:
- accept order submission,
- assign order ids,
- keep orders in-flight,
- emit lifecycle events,
- mutate simulated exchange position after fills,
- expose snapshots for sync services.

### Suggested file
- `src/hummingbot_chan/connectors/simulated_perp_adapter.py`

### Why this matters
The existing mock adapter is enough for snapshot tests, but not enough for lifecycle correctness.

---

## 4.2 Eventful order lifecycle

The system should model order progression through stages such as:
- `PENDING_SUBMIT`
- `OPEN`
- `FILLED`
- `CANCELED`
- `REJECTED`

These do not need to be exchange-perfect, but they must be stable enough to test strategy behavior.

### Suggested supporting files
- `src/hummingbot_chan/connectors/lifecycle.py`
- `src/hummingbot_chan/events/types.py` (extend)
- `src/hummingbot_chan/events/handlers.py` (extend)

---

## 4.3 Awaiting-confirmation execution flow

Phase 3A should deepen the meaning of:
- `awaiting_exchange_confirmation`
- `pending_action`
- `in_flight_order_id`

### Required behavior
After close submission:
- order state marks in-flight close,
- runtime state reflects pending confirmation,
- controller blocks incompatible next actions,
- fill + position sync eventually clears the block.

This is the key behavioral milestone for safe real execution.

---

## 4.4 Simulated fill / cancel / reject handling

The architecture should be able to react to connector-sourced simulated events.

### Required event flows
- submit order -> event emitted -> order marked open
- fill order -> position updated -> order cleared -> runtime updated
- cancel order -> pending state cleared
- reject order -> runtime reject reason recorded

These can be triggered deterministically in tests.

---

## 5. State Model Implications

Phase 3A should make current exchange lifecycle stage explicit.

## 5.1 OrderState additions / usage
Possible required fields:
- `client_order_id`
- `exchange_order_id`
- `order_status`
- `pending_action`
- `awaiting_exchange_confirmation`
- `submission_timestamp`

## 5.2 StrategyRuntimeState additions / usage
Possible required fields:
- `last_event_type`
- `last_execution_status`
- `awaiting_position_sync`
- `last_transition_reason`

## 5.3 PositionState requirements
Should clearly differentiate:
- currently synced exchange position,
- pending local action not yet reflected in exchange position.

---

## 6. Controller Behavior in Phase 3A

The controller must move from “sync-gated submitter” to a more lifecycle-aware coordinator.

### Minimum expected controller behavior
1. Read current synchronized state
2. Refuse incompatible action if pending close/open confirmation exists
3. Submit action through adapter-backed executor
4. Record pending action + in-flight order state
5. Rely on event handling + sync to clear or advance state

### Key gating examples
- if `awaiting_exchange_confirmation=True` -> block new open action
- if connector health degraded -> close-only or no-action depending on policy
- if reverse signal arrives during pending close -> do not emit new action

---

## 7. Execution Layer Changes

Execution should become more lifecycle-shaped.

## 7.1 Submission should produce richer output
A structured execution result should include at least:
- submitted or rejected
- client/exchange order ids
- initial order status
- reduce-only flag
- submission reason/error

## 7.2 Executor should not own the whole lifecycle
Executor submits. It should not also pretend fills already happened.
Lifecycle completion belongs to:
- adapter state,
- sync services,
- event handlers,
- controller gating.

---

## 8. Simulated Connector Testing Model

Phase 3A should remain locally testable and deterministic.

### Recommended simulated behaviors
- immediate open acknowledgment, delayed fill (logical steps, not sleep-heavy timing)
- configurable rejection path
- configurable cancel path
- deterministic fill updates to simulated position snapshot

### Why deterministic matters
You need reliable tests for:
- close-only reversal,
- pending-action blocking,
- fill confirmation clearing state,
- reject/cancel recovery.

---

## 9. Reverse-Signal Close-Only Under Lifecycle Conditions

This is the core behavior to validate before live connector work.

### Example flow
1. Synced exchange position = LONG
2. Signal = SHORT
3. Controller resolves `CLOSE_LONG`
4. Executor submits reduce-only close
5. Order enters in-flight state
6. Controller blocks new actions while awaiting confirmation
7. Fill event occurs
8. Position sync shows FLAT
9. Pending state clears
10. Future cycle may open short only if signal still requires it

### Key invariant
A reverse signal must never cause immediate close-and-open collapse inside one optimistic local step.

---

## 10. Suggested File Additions / Modifications

### New files
- `src/hummingbot_chan/connectors/simulated_perp_adapter.py`
- `src/hummingbot_chan/connectors/lifecycle.py`
- `tests/connectors/test_simulated_perp_adapter.py`
- `tests/events/test_lifecycle_events.py`
- `tests/integration/test_close_confirmation_flow.py`

### Likely modified files
- `src/hummingbot_chan/execution/executor.py`
- `src/hummingbot_chan/execution/result.py`
- `src/hummingbot_chan/events/types.py`
- `src/hummingbot_chan/events/handlers.py`
- `src/hummingbot_chan/state/models.py`
- `src/hummingbot_chan/strategy/controller.py`
- `src/hummingbot_chan/sync/order_sync.py`
- `src/hummingbot_chan/sync/position_sync.py`

---

## 11. Testing Strategy for Phase 3A

### Required tests
1. **Simulated adapter tests**
   - submit order creates in-flight order
   - fill updates exchange position snapshot
   - cancel clears order
   - reject records failure state

2. **Lifecycle event tests**
   - emitted event updates runtime/order state as expected

3. **Controller gating tests**
   - pending confirmation blocks new action
   - reverse signal during pending close does not open opposite side

4. **Integration flow tests**
   - long -> short signal -> close-long submission -> fill -> flat confirmation
   - flat confirmed -> future cycle allowed to open short

### Deferred tests
- real paper/live Hummingbot connector binding
- real exchange timing behavior
- slippage/funding/liquidation modeling

---

## 12. Acceptance Criteria

Phase 3A design is satisfied when implementation can achieve the following:
- simulated connector behaves like a staged perpetual lifecycle, not an instant no-op mock,
- controller respects awaiting-confirmation state,
- reverse-signal close-only rule survives multi-step order/fill/sync flow,
- tests can deterministically validate event-driven close confirmation,
- the codebase is ready for a later real connector binding without replacing core control flow.

---

## 13. Recommended Execution Order

### Step 1
Add simulated perpetual adapter with in-flight order tracking

### Step 2
Add lifecycle enums/models for order progression

### Step 3
Extend events and handlers for fill/cancel/reject flows

### Step 4
Extend state models for awaiting-confirmation lifecycle

### Step 5
Upgrade controller gating for pending confirmation

### Step 6
Add integration tests for reverse-signal close confirmation flow

---

## 14. Recommendation

Phase 3A should be implemented before any live connector binding. If the architecture cannot safely handle simulated close/fill/confirmation semantics, live perpetual integration will only hide design bugs behind network noise.

Once phase 3A is stable and verified, the next logical step will be:
- phase 3B or phase 4: real Hummingbot paper/live connector binding,
- then later: Chan adapter integration on top of a trustworthy execution host.
