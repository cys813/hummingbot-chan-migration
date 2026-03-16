# Hummingbot Chan Phase 4 Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the phase-4 architecture for binding the migration sandbox to real Hummingbot paper/live perpetual connector interfaces while preserving the validated lifecycle semantics, controller gating, and reverse-signal close-only safety established in earlier phases.

**Architecture:** Build on the phase-3A simulated lifecycle architecture by replacing simulated connector behavior with real Hummingbot connector bindings in a controlled way. The architecture should preserve existing internal boundaries: adapter -> sync -> event handling -> controller -> execution, while introducing real connector configuration, event subscription, paper/live mode policies, and operational safety gates.

**Tech Stack:** Python, pytest, Hummingbot perpetual connector APIs, adapter abstraction, paper-trade or sandbox validation, event-driven order/position synchronization

---

## 1. Why Phase 4 Exists

Phase 3A validated the important lifecycle semantics locally:
- staged order submission,
- in-flight state,
- fill/cancel/reject flow,
- position confirmation,
- reverse-signal close-only gating.

However, simulated lifecycle correctness is only a precursor. The real migration question is whether those semantics can survive contact with actual Hummingbot perpetual connector APIs and event flows.

Phase 4 exists to bridge that gap in a controlled way.

---

## 2. Phase 4 Goals

### Primary goals
- Bind the adapter layer to real Hummingbot perpetual connector interfaces
- Support paper/sandbox mode first, with live mode as a later policy layer
- Wire real order/position event streams into the existing event/state architecture
- Preserve controller gating semantics under real connector timing
- Keep reverse-signal close-only behavior safe under real event ordering
- Avoid collapsing Hummingbot-specific details into strategy logic

### Non-goals
- No direct migration of real Chan engine logic yet
- No multi-symbol portfolio orchestration yet
- No production-grade monitoring/ops stack yet
- No broad connector generalization beyond the chosen perpetual trading path

---

## 3. Core Design Principles

### 3.1 Do not bypass the validated architecture
Real connector integration must go through:
- adapter layer,
- sync services,
- event translation,
- controller gating.

Do not let strategy/controller directly call raw connector APIs across the codebase.

### 3.2 Paper-first, live-second
The first successful milestone should be a paper/sandbox path that exercises real connector interfaces while minimizing financial risk.

### 3.3 Translate connector events into local canonical events
The rest of the system should respond to canonical local event types, not exchange- or connector-specific callback payloads.

### 3.4 Connector truth must dominate local intent
If live connector state disagrees with local expectation, the system should degrade safely, mark sync issues, and refuse risky actions until reconciled.

---

## 4. New Phase 4 Layers / Responsibilities

## 4.1 Real Hummingbot Connector Adapter

Introduce an adapter implementation that binds the existing `PerpAdapter` contract to an actual Hummingbot perpetual connector instance.

### Responsibilities
- fetch real position snapshot
- fetch real in-flight / known order state
- submit open/close orders via Hummingbot connector methods
- cancel orders
- normalize connector-side responses into local `ExchangeOrder` / `ExchangePosition`
- expose connector health and readiness state

### Suggested file
- `src/hummingbot_chan/connectors/hummingbot_perp_adapter.py`

---

## 4.2 Event Translation Layer

Real Hummingbot callbacks and connector messages should be translated into local canonical events.

### Responsibilities
- map Hummingbot order created/filled/canceled/completed/rejected callbacks to local `StrategyEvent`
- map connector availability/disconnection/recovery into local runtime events
- avoid raw callback handling inside strategy/controller

### Suggested file
- `src/hummingbot_chan/events/translator.py`

---

## 4.3 Connector Binding / Runtime Wiring Layer

The strategy entrypoint will need a controlled way to:
- instantiate the real adapter,
- subscribe to connector events,
- register event handlers,
- expose paper/live mode policy.

### Suggested file
- `src/hummingbot_chan/strategy/runtime_binding.py`

### Why this layer matters
Without it, runtime wiring logic will leak into `ChanPerpStrategy` and make the entrypoint hard to maintain.

---

## 4.4 Paper/Live Mode Policy Layer

Introduce an explicit mode policy rather than implicit behavior.

### Modes
- `SIMULATED` (existing sandbox path)
- `PAPER` (real connector APIs, no live risk or sandbox-specific restrictions)
- `LIVE` (real connector + strict safety gating)

### Suggested file
- `src/hummingbot_chan/strategy/mode.py`

### Purpose
This avoids scattering “if live then…” conditionals across strategy and adapter code.

---

## 5. State Model Implications

Real connector integration requires stronger runtime visibility.

## 5.1 StrategyRuntimeState additions
Potential fields:
- `connector_name`
- `trading_mode`
- `exchange_ready`
- `last_connector_event_timestamp`
- `last_connector_error`
- `last_order_submission_error`

## 5.2 OrderState additions
Potential fields:
- `exchange_order_status`
- `last_exchange_event`
- `submission_attempts`
- `last_submission_timestamp`

## 5.3 PositionState additions
Potential fields:
- `margin_mode`
- `position_mode`
- `last_exchange_position_hash` (optional helper for reconcile logic)

Not all of these must be implemented immediately, but phase 4 should be designed with them in mind.

---

## 6. Real Event Flow Design

The validated simulated lifecycle should map onto a real connector flow.

### Expected flow
1. controller decides `CLOSE_LONG`
2. executor submits reduce-only close via real adapter
3. adapter returns normalized submission result
4. Hummingbot connector emits order/event callbacks
5. translator maps them into local canonical events
6. event handlers update local runtime/order state
7. sync services reconcile real position/order snapshots
8. controller sees flat confirmed state on later cycle
9. future action becomes eligible

### Critical rule
The system must not rely on submission success alone as proof of position transition.

---

## 7. Reverse-Signal Close-Only Under Real Connector Conditions

This remains the primary safety invariant.

### Required real-world behavior
If current confirmed position is long and signal becomes short:
- only a reduce-only close order is submitted,
- no short open is allowed while order is pending or position remains non-flat,
- only after close confirmation + position sync may a future short open be considered.

### Failure cases to defend against
- order submission accepted but no fill yet
- partial fill leaves residual position
- connector disconnect after submission
- order canceled or rejected
- delayed position sync

The controller + runtime gating must remain conservative in all of these cases.

---

## 8. Safety Gates for Paper vs Live

### Paper mode
- adapter binds to non-live or paper-like Hummingbot path
- logging is verbose
- retry rules may be softer
- designed for validation, not capital protection

### Live mode (design only for now)
- require stricter connector health checks
- require explicit config enablement
- optionally enforce close-only degrade mode when runtime is uncertain
- stronger rejection of stale or partially synchronized state

Even if live mode is not fully implemented in phase 4, the design should reserve clean hooks for it.

---

## 9. Testing Strategy for Phase 4

Phase 4 should still be test-driven and avoid claiming success from integration assumptions.

### Required tests
1. **Adapter normalization tests**
   - real connector payloads or fixtures map correctly into local models

2. **Event translation tests**
   - Hummingbot callback-like payloads become correct local events

3. **Controller/adapter integration tests**
   - submission + translated event + sync results in expected state progression

4. **Paper-mode gating tests**
   - reverse close-only still holds under real adapter event order

5. **Fallback/safety tests**
   - connector unavailable or stale sync blocks risky action

### Optional later tests
- live sandbox smoke tests
- real paper-trading session validation
- long-running reconnect/recovery tests

---

## 10. Suggested File Additions / Modifications

### New files
- `src/hummingbot_chan/connectors/hummingbot_perp_adapter.py`
- `src/hummingbot_chan/events/translator.py`
- `src/hummingbot_chan/strategy/runtime_binding.py`
- `src/hummingbot_chan/strategy/mode.py`
- `tests/connectors/test_hummingbot_perp_adapter.py`
- `tests/events/test_translator.py`
- `tests/strategy/test_runtime_binding.py`

### Likely modified files
- `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- `src/hummingbot_chan/strategy/controller.py`
- `src/hummingbot_chan/execution/executor.py`
- `src/hummingbot_chan/state/models.py`
- `src/hummingbot_chan/events/types.py`
- `README.md`

---

## 11. Recommended Execution Order

### Step 1
Add real Hummingbot adapter contract binding (without full live execution assumptions)

### Step 2
Add event translation layer from connector callbacks to local canonical events

### Step 3
Add runtime binding layer for wiring connector + handlers + strategy

### Step 4
Add trading mode policy (`SIMULATED`, `PAPER`, `LIVE`)

### Step 5
Extend state/runtime models for paper/live connector visibility

### Step 6
Add paper-mode integration tests for reverse close-only event progression

---

## 12. Acceptance Criteria

Phase 4 design is satisfied when implementation can achieve the following:
- real connector interaction is isolated behind adapter and runtime binding layers,
- connector callbacks are translated into local canonical events,
- paper-mode execution exercises the same controller lifecycle semantics as simulation,
- reverse-signal close-only remains safe under real connector timing/order events,
- strategy logic remains decoupled from raw Hummingbot callback details,
- the repo is ready for later Chan adapter integration on top of a more trustworthy execution host.

---

## 13. Recommendation

Phase 4 should target **paper/sandbox binding first** and treat live mode as a stricter policy layer, not the initial implementation target.

Once phase 4 is in place and paper-mode semantics are stable, the migration path becomes much clearer:
- phase 5: Chan adapter / signal bridge,
- then later: selective live deployment hardening.
