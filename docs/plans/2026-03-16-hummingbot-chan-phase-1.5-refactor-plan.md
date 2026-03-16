# Hummingbot Chan Phase 1.5 Refactor Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Refactor the phase-1 Hummingbot-native perpetual strategy skeleton into a cleaner, more extensible architecture that is ready for real connector integration and future Chan signal adapter work.

**Architecture:** Keep the existing repository and validated phase-1 scaffold, but tighten the internal boundaries: use explicit action types, move from ad-hoc orchestration toward context-driven decisioning, split risk from execution guards, and reduce strategy-layer business logic. The result should remain small and testable while removing the most likely blockers for phase 2.

**Tech Stack:** Python, pytest, dataclasses, enums, Hummingbot-facing adapter skeletons

---

## 1. Why This Refactor Exists

The current phase-1 implementation is valid as a tested prototype, but it still has several structural weaknesses that will become expensive once the repository starts integrating with real perpetual connectors and real Chan-derived signals.

The biggest issues are:
- `CLOSE_POSITION` is too ambiguous for perpetual execution semantics,
- decisioning does not yet operate on a complete runtime context,
- cooldown logic is mixed into risk management,
- `ChanPerpStrategy.on_tick()` still carries too much orchestration responsibility.

This refactor is designed to fix those issues **before** phase 2 begins.

---

## 2. Refactor Goals

### Primary goals
- Replace ambiguous string actions with explicit action types
- Make close actions side-aware (`CLOSE_LONG`, `CLOSE_SHORT`)
- Introduce a reusable `DecisionContext`
- Split risk validation from execution timing / dispatch guard logic
- Move orchestration out of `ChanPerpStrategy` into a dedicated controller/coordinator
- Improve state expressiveness for future connector/event integration
- Preserve full local testability

### Non-goals
- No real Chan engine integration yet
- No real exchange connector integration yet
- No multi-symbol support yet
- No persistence/database layer yet

---

## 3. Proposed Architectural Changes

## 3.1 Explicit action model

Replace loosely-typed action strings with an explicit action enum or equivalent action type layer.

### Current problem
The current action model includes `CLOSE_POSITION`, which does not encode whether the strategy is closing a long or short position.

### Refactor target
Introduce explicit action types such as:
- `OPEN_LONG`
- `OPEN_SHORT`
- `CLOSE_LONG`
- `CLOSE_SHORT`
- `NO_ACTION`

Optional future extension:
- `REDUCE_LONG`
- `REDUCE_SHORT`
- `REVERSE_TO_LONG`
- `REVERSE_TO_SHORT`

Phase 1.5 should only implement what is needed for current behavior.

---

## 3.2 DecisionContext

### Current problem
`ActionResolver.resolve(signal, position_state)` is too narrow and will force later logic into the strategy entrypoint or unrelated layers.

### Refactor target
Create a `DecisionContext` model that contains the minimum runtime inputs needed for deterministic decisioning.

Recommended fields:
- `signal_state`
- `position_state`
- `order_state`
- `runtime_state`

Optional metadata:
- `now_ts`
- `symbol`

The action resolver should depend on `DecisionContext`, not raw scattered arguments.

---

## 3.3 Split RiskManager from ExecutionGuard

### Current problem
`RiskManager` currently handles both true risk checks and execution throttling through cooldown logic.

### Refactor target
Separate these concerns:

#### RiskManager
Owns:
- position cap checks
- leverage checks
- future notional/portfolio risk hooks

#### ExecutionGuard (or DispatchGuard)
Owns:
- cooldown / minimum action interval
- duplicate action suppression
- pending-order blocking rules
- basic execution timing constraints

This improves reasoning, observability, and future debugging.

---

## 3.4 Strategy controller / pipeline coordinator

### Current problem
`ChanPerpStrategy.on_tick()` currently orchestrates signal fetch, state setup, decisioning, risk checks, and execution inline.

### Refactor target
Introduce a dedicated coordinator, for example:
- `StrategyController`
- `PipelineCoordinator`

Responsibilities:
- read state
- construct `DecisionContext`
- resolve action
- run guard/risk checks
- prepare order intent
- update runtime/order state
- return structured result to strategy entrypoint

`ChanPerpStrategy` should become a thin Hummingbot-facing adapter that delegates business orchestration.

---

## 3.5 State model improvements

### Current problem
The existing state objects are enough for tests but not rich enough for execution-stage reasoning.

### Refactor target
Extend state models modestly with fields that reflect execution phase.

Suggested additions:

#### PositionState
- `last_update_timestamp`
- `source` (e.g. `local`, `exchange`)

#### OrderState
- `pending_action`
- `in_flight_order_id`
- `in_flight_order_side`
- `in_flight_reduce_only`

#### StrategyRuntimeState
- `last_decision_reason`
- `last_reject_reason`
- `last_execution_status`
- `last_sync_timestamp`

Do not overbuild; add only what the new orchestration layer will actually use.

---

## 3.6 Structured outcome/log objects

### Current problem
The strategy currently logs with `print()` and does not expose structured orchestration outcomes.

### Refactor target
Introduce a structured result object for each evaluation cycle, for example:
- resolved action
- whether blocked by guard
- whether blocked by risk
- order intent if any
- human-readable reason

This does not require a full logging framework, but the controller should return structured data that can later feed logs, metrics, or event handlers.

---

## 4. Recommended File-Level Changes

### New files (proposed)
- `src/hummingbot_chan/decision/action_types.py`
- `src/hummingbot_chan/decision/context.py`
- `src/hummingbot_chan/execution/guard.py`
- `src/hummingbot_chan/strategy/controller.py`
- `tests/decision/test_action_types.py`
- `tests/decision/test_context.py`
- `tests/execution/test_guard.py`
- `tests/strategy/test_controller.py`

### Files likely to change
- `src/hummingbot_chan/decision/action_resolver.py`
- `src/hummingbot_chan/execution/executor.py`
- `src/hummingbot_chan/risk/risk_manager.py`
- `src/hummingbot_chan/state/models.py`
- `src/hummingbot_chan/state/store.py`
- `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- existing tests under `tests/decision/`, `tests/execution/`, `tests/strategy/`, `tests/integration/`

---

## 5. Implementation Sequence

### Task A — Introduce explicit action types
- create action enum / action type model
- replace raw action strings in resolver/executor/tests
- keep semantics identical to current phase-1 behavior

### Task B — Replace `CLOSE_POSITION` with side-aware close actions
- resolver emits `CLOSE_LONG` / `CLOSE_SHORT`
- executor consumes these directly
- remove close-side guessing logic

### Task C — Add `DecisionContext`
- define context model
- update resolver to consume context
- update tests accordingly

### Task D — Add `ExecutionGuard`
- move cooldown logic out of `RiskManager`
- keep `RiskManager` focused on risk checks only
- ensure tests cover both refusal classes separately

### Task E — Add controller/coordinator
- create strategy controller to orchestrate one evaluation cycle
- move most business logic out of `ChanPerpStrategy.on_tick()`
- return structured result from controller

### Task F — Improve state models
- add minimal execution-phase state fields
- update store/tests
- avoid speculative over-design

### Task G — Add structured evaluation result
- return decision/execution outcome object from controller
- use strategy layer only for Hummingbot lifecycle adaptation and output hooks

### Task H — Re-run and tighten integration tests
- verify the full pipeline still works
- specifically verify reverse-signal close-only behavior under the new action model

---

## 6. Acceptance Criteria

Phase 1.5 is complete when all of the following are true:

- there are no ambiguous close actions in the decision/execution path,
- `ActionResolver` depends on a context object rather than bare signal + position,
- cooldown logic no longer lives inside `RiskManager`,
- `ChanPerpStrategy.on_tick()` acts primarily as an adapter/delegator,
- tests pass locally from repo root with `pytest -q`,
- the repository is better prepared for phase-2 connector integration without ballooning complexity.

---

## 7. Recommendation for Execution

This refactor is worth doing **before** any real perpetual connector work. It is small enough to complete quickly, but valuable enough to prevent multiple future rewrites.

After phase 1.5 lands, phase 2 should focus on:
- connector-facing position synchronization,
- exchange/event-aware execution semantics,
- replacing stub signals with a real adapter boundary for Chan logic.
