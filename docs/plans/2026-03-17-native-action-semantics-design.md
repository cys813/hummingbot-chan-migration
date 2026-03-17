# Native Action Semantics Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Define a clean action-semantics layer on top of the current native Chan signal path so that repeated directional signals are converted into meaningful, deduplicated execution intents rather than being treated as raw per-bar trade actions.

**Architecture:** Preserve the current native signal generation path as the source of directional intent, but insert a lightweight action-semantics layer that tracks prior effective state and emits action transitions only when strategy-relevant changes occur. This transforms the system from a pure signal stream into a trade-intent stream suitable for eventual execution integration.

**Tech Stack:** Python, dataclasses/enums, stateful transition logic, pytest, deterministic replay verification

---

## 1. Why This Phase Is Necessary

The current native path now has:
- migrated Chan core,
- converged signal policy,
- native wrapper/bridge integration,
- DataFrame-first runtime contract,
- successful replay output.

However, benchmark inspection has shown that the current runtime output is still better described as a **signal stream** than an **action stream**.

Example symptom:
- many consecutive bars emit `LONG` or `SHORT` repeatedly,
- but a real execution host should only react when the actionable state changes.

Without an action-semantics layer, the system risks:
- duplicate trade intents,
- overcounted “signals emitted,”
- ambiguous transition behavior,
- and difficulty bridging into real execution logic safely.

---

## 2. Core Distinction: Signal vs Action

### Signal stream
Represents the strategy’s directional view on each bar:
- `LONG`
- `SHORT`
- `HOLD`

Signals are useful for analysis and parity.
They are not necessarily safe as direct execution triggers.

### Action stream
Represents deduplicated execution-relevant changes, for example:
- `ENTER_LONG`
- `ENTER_SHORT`
- `NO_ACTION`
- optionally later: `EXIT_LONG`, `EXIT_SHORT`, `REVERSE_TO_LONG`, `REVERSE_TO_SHORT`

Action semantics is what execution-facing code should consume.

---

## 3. Immediate Design Goal

Do not jump to a fully realistic position engine yet.
The immediate objective is smaller and clearer:

> Convert repeated identical directional signals into stable, deduplicated action transitions.

This gives the system a better execution-facing interface without prematurely embedding full order/position semantics.

---

## 4. Recommended First-Phase Action Model

### Minimal transition vocabulary
For the first pass, define action semantics around:
- `ENTER_LONG`
- `ENTER_SHORT`
- `NO_ACTION`

### Why not more yet?
Because the current native host path still needs a clean dedupe layer before a richer execution-state model is useful.

If this phase succeeds, later evolution can add:
- `EXIT_LONG`
- `EXIT_SHORT`
- `REVERSE_TO_LONG`
- `REVERSE_TO_SHORT`
- explicit flat/close semantics

---

## 5. Proposed Initial Transition Rules

Assume a tracked last effective signal state.

### Rule A: First directional emergence
- previous effective state = none/unknown/hold
- current signal = `LONG`
- action -> `ENTER_LONG`

- previous effective state = none/unknown/hold
- current signal = `SHORT`
- action -> `ENTER_SHORT`

### Rule B: Repeated same-direction signal
- previous effective state = `LONG`
- current signal = `LONG`
- action -> `NO_ACTION`

- previous effective state = `SHORT`
- current signal = `SHORT`
- action -> `NO_ACTION`

### Rule C: Opposite-direction change
First-pass design choice:
- previous effective state = `LONG`
- current signal = `SHORT`
- action -> `ENTER_SHORT` (with transition metadata indicating reversal)

- previous effective state = `SHORT`
- current signal = `LONG`
- action -> `ENTER_LONG` (with transition metadata indicating reversal)

This is not yet full execution semantics, but it captures real state change.

### Rule D: HOLD behavior
First-phase recommendation:
- treat `HOLD` as “no new action” rather than automatic exit.

Reason:
- current system is still converging toward execution host integration,
- forcing `HOLD -> EXIT` semantics too early may introduce false transitions.

So:
- previous `LONG`, current `HOLD` -> `NO_ACTION`
- previous `SHORT`, current `HOLD` -> `NO_ACTION`

This keeps the phase focused on dedupe and transition detection.

---

## 6. Recommended State Tracking

A minimal action-semantics layer should track at least:
- `last_signal`
- `last_action`
- `transition_count`

Potentially later:
- `effective_position_state`
- `last_non_hold_signal`
- `last_transition_timestamp`

For this phase, keep it intentionally light.

---

## 7. Result Model Changes

The current runtime results emphasize signal counts.
For execution-facing usage, split metrics into at least two categories.

### Recommended new fields
- `signals_generated`
- `action_transitions`
- `action_history`
- `last_effective_signal`

### Why this matters
This lets the system distinguish:
- how often the strategy expressed a directional view,
- versus how often that view actually changed in a way an execution host would care about.

---

## 8. Suggested Module Placement

### Option A — Native runtime layer
Add the semantics inside native integration modules, for example:
- `src/hummingbot_chan/hb_integration/action_semantics.py`

This is my recommendation because the concern is host-facing, not Chan-core-facing.

### Option B — Put logic directly inside `native_bridge.py`
This may be acceptable for a first pass if the logic stays small, but risks mixing responsibilities.

### Recommendation
Prefer:
- `hb_integration/action_semantics.py`

and keep `native_bridge.py` focused on runtime orchestration.

---

## 9. Suggested New/Updated Types

### New enum or constant set
- `ENTER_LONG`
- `ENTER_SHORT`
- `NO_ACTION`

### New dataclass
For example:
- `ActionTransition`
  - `action`
  - `current_signal`
  - `previous_signal`
  - `bar_index`
  - `reason`

This would make replay inspection and future execution bridging much easier.

---

## 10. Validation Strategy

### Validation layer 1 — Unit transition rules
Tests should verify:
- repeated LONG does not emit repeated enter-long actions
- repeated SHORT does not emit repeated enter-short actions
- LONG -> SHORT produces a transition
- SHORT -> LONG produces a transition
- HOLD does not automatically emit exits in first pass

### Validation layer 2 — Replay result metrics
Replay run should expose both:
- signal count,
- transition count.

### Validation layer 3 — Manual benchmark sanity
On a realistic BTC/ETH/SOL window, transition counts should be much smaller than raw signal counts.

---

## 11. Risks and Tradeoffs

### Risk 1: HOLD semantics may later need to mean exit
**Mitigation:** explicitly document that first-phase `HOLD` means no new action, not flatten.

### Risk 2: Reversal semantics may need to split into exit+enter later
**Mitigation:** keep transition metadata rich enough to evolve later without rewriting from scratch.

### Risk 3: Overbuilding a position model too early
**Mitigation:** keep this phase focused on dedupe and action transitions only.

---

## 12. Acceptance Criteria

This design is successful when implementation can achieve all of the following:
- repeated same-direction signals do not emit repeated action transitions,
- opposite-direction changes do emit transitions,
- replay output distinguishes signal count from action-transition count,
- native path becomes more execution-meaningful without requiring a full position engine,
- behavior remains deterministic and testable.

---

## 13. Recommendation

Implement a minimal action-semantics layer now, before deeper execution integration.

This is the cleanest way to convert the native path from “useful directional signal stream” into “usable trade-intent stream,” which is the next necessary step toward real execution safety.
