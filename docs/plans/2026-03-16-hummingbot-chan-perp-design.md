# Hummingbot Chan Perpetual Strategy Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design a Hummingbot-native single-symbol perpetual futures strategy skeleton for future Chan-theory integration, while keeping the original quant trading system independent for ongoing research and evolution.

**Architecture:** The first phase builds a Hummingbot-native strategy shell focused on perpetual connector integration, position/execution state management, and a replaceable signal-engine interface. Chan logic is intentionally stubbed at first; the repository validates lifecycle, signal-to-order mapping, and risk gates without coupling to the original research system.

**Tech Stack:** Python, Hummingbot strategy framework, perpetual connectors, pytest, Git

---

## 1. Scope

### In scope (phase 1)
- Single-symbol perpetual futures strategy
- Hummingbot-native strategy entrypoint and lifecycle wiring
- Replaceable signal provider interface with stub/mock implementation
- Position/execution state model
- Basic risk controls
- Signal handling rule: **reverse signal closes current position only; does not immediately flip direction**
- Design and implementation plan documents in the new repository

### Out of scope (phase 1)
- Real Chan-theory structural engine migration
- Multi-symbol support
- Advanced multi-timeframe Chan orchestration
- Portfolio allocator
- Full research/backtest framework parity with the original quant system
- Direct modification of the original project at `/home/cys/projects/crypto-quant-system`

---

## 2. Repository Role

Repository: `/home/cys/projects/hummingbot-chan-migration`

This repository is the **Hummingbot-side migration sandbox**. It should:
- contain the Hummingbot-native strategy skeleton,
- define stable integration interfaces for future Chan logic,
- remain decoupled from the original quant system during phase 1,
- allow iterative migration without blocking ongoing alpha research in the existing project.

The original quant project remains the source of truth for Chan research and evolution.

---

## 3. Approaches Considered

### Approach A — Thin native strategy shell
Build only the minimum Hummingbot-native shell: connector integration, lifecycle hooks, state, execution policy, and a stub signal engine.

**Pros**
- Fastest validation of Hummingbot fit
- Lowest coupling risk
- Simplest debugging path
- Clean migration boundary

**Cons**
- Little immediate strategy sophistication
- More scaffolding than alpha value in phase 1

### Approach B — Mid-weight native strategy with internal candle/state services
Add internal candle cache and richer signal plumbing now, while still stubbing Chan logic.

**Pros**
- Closer to future target architecture
- Fewer refactors later if Hummingbot proves suitable

**Cons**
- More up-front complexity
- Higher risk of premature architecture choices

### Approach C — Full native Chan rewrite from day one
Model the future complete system immediately inside Hummingbot.

**Pros**
- Maximum architectural completeness

**Cons**
- Highest delivery risk
- Hardest to verify equivalence with original strategy
- Most likely to entangle research logic with execution constraints too early

### Recommendation
Choose **Approach A** for phase 1. It matches the current goal: validate Hummingbot as a perpetual execution host before migrating actual Chan logic.

---

## 4. Product Decision Summary

### Fixed decisions for phase 1
- Strategy shape: **Hummingbot-native**
- Migration mode: **strategy skeleton first, Chan logic later**
- Market type: **single-symbol perpetual futures**
- Reverse-signal behavior: **close current position only; do not auto-flip**

### Why the reverse-signal rule matters
For a first Hummingbot-native live execution design, auto-flip adds avoidable complexity:
- order sequencing race conditions,
- partial close/open overlap,
- leverage and notional recalculation during transition,
- harder debugging of state machine correctness.

By defaulting to **close-only on reverse signal**, phase 1 gains:
- simpler state transitions,
- clearer logs and observability,
- lower risk during early live or paper validation.

---

## 5. Target Architecture

### 5.1 High-level layers

1. **Strategy Entrypoint Layer**
   - Hummingbot lifecycle hooks
   - connector binding
   - timing/event dispatch

2. **Signal Layer**
   - provider interface for action intent
   - stub/mock implementation in phase 1
   - future Chan adapter in later phases

3. **Decision Layer**
   - translates signal + current position state into target action
   - enforces reverse-signal close-only rule

4. **Execution Layer**
   - converts target action into Hummingbot order instructions
   - manages order submission/cancel/update workflow

5. **Risk Layer**
   - position cap
   - leverage bounds
   - cooldown / order interval
   - optional safety stop hooks

6. **State Layer**
   - tracks signal state, position state, pending orders, timestamps, execution transitions

### 5.2 Proposed module layout

```text
/home/cys/projects/hummingbot-chan-migration/
  docs/
    plans/
  src/
    hummingbot_chan/
      strategy/
        chan_perp_strategy.py
        config.py
      signal_engine/
        base.py
        stub.py
      decision/
        action_resolver.py
      execution/
        executor.py
        order_policy.py
      risk/
        risk_manager.py
      state/
        models.py
        store.py
      logging/
        events.py
  tests/
    strategy/
    signal_engine/
    decision/
    execution/
    risk/
    state/
```

This layout keeps business concerns separated and makes it easier to replace the stub signal engine later.

---

## 6. Core Interfaces

### 6.1 Signal interface
Phase 1 should standardize signal output around strategy intent rather than raw order instructions.

Suggested signal enum:
- `LONG`
- `SHORT`
- `FLAT`
- `HOLD`

Suggested payload:
- `symbol`
- `timestamp`
- `signal`
- `reason`
- `confidence` (optional)

Important rule:
- the signal layer **does not place orders**;
- it only expresses directional intent.

### 6.2 Decision interface
Decision logic consumes:
- current signal,
- current position side and size,
- pending order state,
- risk permissions,
- cooldown constraints.

It outputs a normalized action such as:
- `OPEN_LONG`
- `OPEN_SHORT`
- `CLOSE_POSITION`
- `NO_ACTION`

Reverse-signal decision policy in phase 1:
- current long + `SHORT` signal -> `CLOSE_POSITION`
- current short + `LONG` signal -> `CLOSE_POSITION`
- flat + `LONG` signal -> `OPEN_LONG`
- flat + `SHORT` signal -> `OPEN_SHORT`
- any side + `FLAT` signal -> `CLOSE_POSITION`

### 6.3 Execution interface
Execution should receive a normalized action and produce exchange-facing instructions.

Responsibilities:
- submit orders,
- avoid duplicate submissions,
- respect min interval/cooldown,
- coordinate close before any future reopen logic,
- record intent/result for logs and tests.

---

## 7. State Model

Phase 1 should explicitly model state instead of hiding it inside callbacks.

### Suggested state objects
- `SignalState`
  - last signal
  - signal timestamp
  - signal reason
- `PositionState`
  - side (`LONG`, `SHORT`, `FLAT`)
  - size
  - entry price (if available)
  - leverage
- `OrderState`
  - pending open order id
  - pending close order id
  - last action
  - last action timestamp
- `StrategyRuntimeState`
  - symbol
  - status flags
  - cooldown until
  - last error

### Why explicit state matters
This strategy is expected to grow from a stub into a real migration target. Explicit state:
- improves debuggability,
- makes test cases deterministic,
- reduces hidden coupling to Hummingbot callbacks,
- simplifies future Chan integration.

---

## 8. Risk Model (Phase 1)

Phase 1 risk should be intentionally minimal but strict.

### Required controls
- maximum position size / notional cap
- leverage ceiling
- minimum interval between actions
- optional close-only safety mode switch
- no immediate reverse flip after opposite signal

### Deferred controls
- adaptive stop loss
- volatility sizing
- funding-aware suppression
- drawdown-based shutdown
- portfolio-level allocator

The risk layer must be able to reject execution even when the signal layer emits a valid signal.

---

## 9. Logging and Observability

The design should prioritize debugging clarity.

Every meaningful decision should be observable:
- signal received,
- current position state,
- risk check result,
- resolved action,
- execution attempt,
- execution outcome,
- no-action reason.

Examples of useful log reasons:
- `reverse_signal_close_only`
- `cooldown_active`
- `already_flat`
- `pending_order_exists`
- `risk_rejected_max_position`

This matters because phase 1 success is mostly about proving correct orchestration, not alpha quality.

---

## 10. Testing Strategy

Phase 1 tests should not depend on real exchange connectivity.

### Minimum test coverage
1. **Signal layer tests**
   - stub produces deterministic outputs
2. **Decision layer tests**
   - flat + long -> open long
   - flat + short -> open short
   - long + short -> close only
   - short + long -> close only
   - long + flat -> close
   - flat + hold -> no action
3. **Risk tests**
   - reject action when cap exceeded
   - reject action when cooldown active
4. **Execution tests**
   - action maps to correct execution intent
   - duplicate action is suppressed when order pending
5. **Strategy integration-lite tests**
   - lifecycle calls produce expected decision/execution sequence using mocks

### Deferred testing
- live exchange integration tests
- parity tests versus original Chan logic
- high-volume backtests

---

## 11. Design Risks and Mitigations

### Risk 1: Hummingbot lifecycle complexity distorts strategy behavior
**Mitigation:** keep decision logic pure and testable outside the strategy entrypoint.

### Risk 2: Future Chan integration forces major refactor
**Mitigation:** define signal-provider interface now and isolate stub implementation behind it.

### Risk 3: Reverse handling becomes ambiguous under pending orders
**Mitigation:** define a strict action resolver and explicit pending order state model.

### Risk 4: Repository accidentally duplicates the original research system
**Mitigation:** keep research logic out of scope in phase 1 and document the repository boundary clearly.

---

## 12. Recommended Next Step

The next step is to write the implementation plan for phase 1, focused on:
- repository skeleton,
- core interfaces,
- state models,
- stub signal engine,
- action resolver,
- risk manager,
- execution adapter,
- tests for the reverse-signal close-only policy.

Once that plan is approved, implementation should proceed incrementally with tests first.
