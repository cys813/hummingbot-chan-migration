# Position-Aware Action Semantics Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design a position-aware action-semantics layer for the native Chan path so that the migrated strategy can support meaningful action types such as entering, adding, and reversing positions, instead of collapsing all repeated directional intent into a simplistic deduped no-action model.

**Architecture:** Preserve the current native signal-generation path, but replace the simplistic signal-dedupe concept with a richer action-semantics layer that reasons about current effective position state, last signal, and action transitions. The design should support position expansion (adding), directional reversal, and hold semantics in a way that can later map more naturally into Hummingbot-hosted execution behavior.

**Tech Stack:** Python, dataclasses/enums, stateful transition logic, pytest, position-aware result modeling

---

## 1. Why a Position-Aware Layer Is Needed

The earlier action-semantics idea solved one real problem:
- repeated same-direction signals should not be treated as repeated trade entries.

However, a purely non-pyramiding dedupe model would introduce a new problem:
- it would eliminate the possibility of same-direction add-to-position behavior.

For a Chan strategy, that is too aggressive.
The migration should not quietly simplify away a potentially important strategy capability.

That means the next semantic layer must ask not only:
- what is the current signal,

but also:
- what is the current effective position state,
- whether the strategy is already in that direction,
- and whether the new signal should mean hold, add, or reverse.

---

## 2. Core Design Principle

### Signal semantics and position semantics are different
A signal tells you directional intent.
A position-aware action tells you what to do **given the current held state**.

Examples:
- signal = `LONG`, no position -> `ENTER_LONG`
- signal = `LONG`, already long -> could be `ADD_LONG` or `HOLD`
- signal = `SHORT`, currently long -> `REVERSE_TO_SHORT` or equivalent staged reversal

This is the key design shift.

---

## 3. First-Phase Position-Aware Action Vocabulary

For the first position-aware pass, the action vocabulary should include:
- `ENTER_LONG`
- `ENTER_SHORT`
- `ADD_LONG`
- `ADD_SHORT`
- `HOLD`
- `REVERSE_TO_LONG`
- `REVERSE_TO_SHORT`

### Deferred for later
- `REDUCE_LONG`
- `REDUCE_SHORT`
- partial exits
- multi-step scaling ladders
- full portfolio allocation semantics

This keeps the first phase useful without exploding complexity.

---

## 4. Minimum Required State

The semantics layer should reason over a compact but explicit position-aware state.

### Recommended fields
- `effective_side` (`LONG`, `SHORT`, `FLAT`)
- `entry_count` or `position_level`
- `last_signal`
- `last_action`

### Optional later fields
- current size / exposure
- average entry price
- max add count
- pending reversal state
- cooldown / add spacing

For the first pass, a small position-state abstraction is enough.

---

## 5. Initial Transition Rules

## 5.1 Flat state
When current effective side is `FLAT`:
- signal `LONG` -> `ENTER_LONG`
- signal `SHORT` -> `ENTER_SHORT`
- signal `HOLD` -> `HOLD`

## 5.2 Existing long position
When current effective side is `LONG`:
- signal `LONG` -> either `ADD_LONG` or `HOLD`
- signal `SHORT` -> `REVERSE_TO_SHORT`
- signal `HOLD` -> `HOLD`

## 5.3 Existing short position
When current effective side is `SHORT`:
- signal `SHORT` -> either `ADD_SHORT` or `HOLD`
- signal `LONG` -> `REVERSE_TO_LONG`
- signal `HOLD` -> `HOLD`

---

## 6. The Hard Question: When Does Same-Direction Signal Mean ADD vs HOLD?

This is the central design question of this phase.

### Recommended first-phase policy
Do not attempt a full capital-sizing engine yet.
Instead, define a simple, explicit first rule such as:

#### Option A — Allow add on repeated same-direction signal up to a cap
- if signal repeats in same direction and `entry_count < max_adds`
- emit `ADD_LONG` or `ADD_SHORT`

#### Option B — Add only on “new structural trigger”
- repeated same direction alone is not enough
- require a fresh buy/sell point or signal metadata indicating a new trigger

### Recommendation
Prefer **Option B** if enough metadata is available, because it is less noisy.
If not yet available, use Option A with a strict max-add cap as an interim model.

This decision should be explicit, not accidental.

---

## 7. Recommended First-Phase Add Rule

Given current implementation maturity, I recommend this order:

### First pass add policy
- repeated same-direction signal may emit `ADD_LONG` / `ADD_SHORT`
- but only if:
  - the current signal is directional,
  - the previous effective side matches,
  - the add count is below a configured maximum,
  - and the current bar produces a fresh actionable signal event, not just passive carry-forward.

This avoids the naive “LONG every bar = add every bar” failure mode.

So the semantics layer needs more than just direction — it should know whether the current signal instance is **freshly actionable**.

---

## 8. Hold Semantics

### Hold should not imply flat by default
In the first position-aware phase:
- `HOLD` should usually mean “maintain current state, emit no new action”
- not “close current position”

This keeps hold semantics aligned with the current migration direction and avoids adding accidental exit behavior.

Explicit exits can come later when exit logic is modeled intentionally.

---

## 9. Reversal Semantics

For now, allow reversal to be represented as a single semantic event:
- `REVERSE_TO_LONG`
- `REVERSE_TO_SHORT`

This is suitable at the policy layer.

Later, execution integration may decompose this into:
- exit current side
- then enter opposite side

But the semantics layer should still express the higher-level intent cleanly.

---

## 10. Result Model Implications

Native backtest/runtime results should eventually expose at least:
- `signals_generated`
- `action_transitions`
- `transition_history`
- `last_effective_side`
- `entry_count`

This will make the native path far more interpretable in benchmark and runtime usage.

---

## 11. Suggested Module Placement

### New module recommendation
- `src/hummingbot_chan/hb_integration/position_action_semantics.py`

This module can contain:
- action enums
- position state dataclass
- transition resolver

### Why separate module?
Because this concern is distinct from:
- Chan core analysis
- signal provider logic
- bridge/runtime orchestration

Keeping it separate will reduce confusion.

---

## 12. Validation Strategy

### Validation layer 1 — Unit transition tests
Verify:
- flat -> enter
- same side -> hold/add
- opposite side -> reverse
- hold -> no new action

### Validation layer 2 — Add-limit behavior
Verify repeated same-direction signals do not cause infinite add spam.

### Validation layer 3 — Replay sanity
Replay results should now expose both:
- raw directional signal history,
- action transition history,
- and a much smaller transition count than raw signal count.

---

## 13. Risks and Tradeoffs

### Risk 1: Overcomplicating too early
**Mitigation:** keep first pass limited to enter/add/hold/reverse only.

### Risk 2: Add rule may still be too noisy
**Mitigation:** require fresh actionable event or strict add cap.

### Risk 3: Reversal as one semantic event may not map 1:1 to execution later
**Mitigation:** treat reversal as policy intent, not execution detail.

### Risk 4: Hold semantics may later need refinement
**Mitigation:** explicitly document that first-phase hold means no new action, not flatten.

---

## 14. Acceptance Criteria

This design is successful when implementation can:
- distinguish direction signals from position-aware actions,
- support enter/add/hold/reverse semantics,
- avoid collapsing all same-side signals to `NO_ACTION`,
- avoid turning all repeated same-side signals into uncontrolled add spam,
- produce structured transition output that is more suitable for execution integration.

---

## 15. Recommendation

Proceed with a first position-aware action layer that supports:
- `ENTER_LONG`
- `ENTER_SHORT`
- `ADD_LONG`
- `ADD_SHORT`
- `HOLD`
- `REVERSE_TO_LONG`
- `REVERSE_TO_SHORT`

Keep the rules simple, explicit, and capped.
This is the right next step if the migration must preserve the possibility of add-to-position behavior rather than hardcoding a non-pyramiding model.
