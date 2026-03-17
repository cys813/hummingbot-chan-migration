# Add Cadence and Add Gating Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design a more disciplined same-direction add-to-position policy for the native Chan strategy path so that the system preserves scaling-in capability while avoiding overly rapid add saturation across consecutive bars.

**Architecture:** Build on the new position-aware action-semantics layer by introducing explicit add-cadence and add-gating rules. The purpose is not to remove add semantics, but to constrain when `ADD_LONG` and `ADD_SHORT` may occur so they better reflect fresh strategic opportunity rather than simple directional persistence.

**Tech Stack:** Python, dataclasses/enums, stateful transition logic, replay-based benchmarking, deterministic policy rules

---

## 1. Why This Phase Is Needed

The first position-aware benchmark already showed the key behavior pattern:
- transition counts are much lower than raw signal counts,
- the system can enter, add, hold, and reverse,
- but once a direction becomes active, add actions can accumulate very quickly,
- often reaching the maximum add level in only a few bars.

This is not necessarily a bug, but it is an important behavioral choice.
If left unconstrained, the strategy risks behaving as:
- “direction confirmed -> fill to max size as fast as possible,”

instead of:
- “direction confirmed -> add in a measured, structurally justified way.”

This phase exists to enforce that distinction.

---

## 2. Core Design Goal

Preserve add-to-position capability while answering this question explicitly:

> When should a repeated same-direction signal count as a new add opportunity rather than just a continued hold state?

The system should not accidentally treat every same-direction confirmation as a fresh add event.

---

## 3. Two Necessary Control Dimensions

The add policy should be constrained by **both** of these dimensions:

### 3.1 Cadence control (time/bar spacing)
Even if repeated same-direction signals continue to appear, adds should not happen on every consecutive bar.

### 3.2 Freshness/trigger control
Even after enough bars have passed, an add should still require a fresh actionable trigger, not just stale directional continuity.

These two dimensions should work together.

---

## 4. Recommended First-Phase Cadence Rule

### `min_bars_between_adds`
Introduce a rule such as:
- once an add occurs,
- another add in the same direction cannot occur until at least `N` new bars have passed.

### Suggested initial default
- `min_bars_between_adds = 3`

### Why 3 is a good first value
- strong enough to block immediate add spam,
- weak enough not to suppress all scaling behavior,
- easy to reason about and benchmark.

This should be configurable, not hardcoded forever.

---

## 5. Recommended First-Phase Freshness Rule

The current position-aware design already introduced the idea of “fresh actionable signal.”
This must now be made stricter and clearer for add behavior.

### Required distinction
A same-direction signal should not become `ADD_LONG` / `ADD_SHORT` merely because:
- the current bar still favors the same direction.

Instead, add should require a **fresh trigger event** such as one of:
- a new buy/sell point entering scope,
- a new zhongshu breakout condition,
- a newly recognized actionable structural event.

### Important note
If the current implementation cannot yet express these as separate trigger types cleanly, the first pass may use a simpler proxy, but the design should still preserve the intent:
- same direction alone is insufficient.

---

## 6. Proposed First-Phase Add Rule

An add action is allowed only if **all** of the following are true:

1. current effective side already matches the new signal direction,
2. current entry count is below `max_adds`,
3. current signal is marked as freshly actionable,
4. at least `min_bars_between_adds` bars have elapsed since the last add in that direction.

If any of these fail:
- emit `HOLD`, not `ADD_*`.

This rule is simple, testable, and strategically reasonable.

---

## 7. Recommended State Extensions

The current position-aware state likely needs a little more memory to enforce cadence properly.

### Suggested fields
- `last_add_bar_index`
- `last_add_direction`
- optionally `last_fresh_trigger_id` if trigger dedupe becomes important

### Why this matters
Without tracking the last add event explicitly, cadence control will be unreliable or overly implicit.

---

## 8. Add Semantics vs Reversal Semantics

Add gating should only affect same-direction add behavior.
It should **not** delay or suppress reversals by default.

### This means
- `LONG -> SHORT` should still resolve as reversal when appropriate
- `SHORT -> LONG` should still resolve as reversal when appropriate
- cadence rules apply to `ADD_LONG` and `ADD_SHORT`, not to reversal transitions

This keeps the policy understandable.

---

## 9. Benchmark Expectations After Add Gating

Once cadence/gating is implemented, the native benchmark should show:

### Desired changes
- fewer `ADD_LONG` / `ADD_SHORT` transitions
- same or similar raw directional signal count
- lower chance of hitting max add count immediately after entry
- more bars classified as `HOLD` between adds

### What should not break
- ability to enter a new direction
- ability to reverse
- ability to scale into a position when conditions remain favorable

---

## 10. Potential Future Enhancements (Not in First Pass)

### 10.1 Add spacing by trigger type
Different fresh triggers could justify different add cadence.

### 10.2 Volatility-aware add spacing
High-volatility periods may require wider spacing.

### 10.3 Position-size-aware gating
Later, add behavior may depend on actual notional or exposure instead of entry-count only.

### 10.4 Reverse cooldown
If reversals later prove too noisy, that should be treated separately from add cadence.

These are useful later, but not part of the first disciplined add-policy pass.

---

## 11. Suggested Module Placement

The logic should remain inside the position-aware semantics layer, not the Chan core.

### Recommended touch points
- `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- maybe `native_strategy.py` only for plumbing/config passing

### Why
Add cadence is execution-facing policy, not structural analysis.
It belongs with action semantics, not with Chan structure recognition.

---

## 12. Validation Strategy

### Validation layer 1 — Unit tests
Verify:
- add blocked if `min_bars_between_adds` not satisfied
- add blocked if no fresh actionable trigger
- add allowed if both conditions are satisfied
- reversal unaffected by add cadence rules

### Validation layer 2 — Replay tests
Verify benchmark-style replay shows:
- fewer adds,
- less immediate saturation to max add count,
- still preserves directional transitions and occasional scaling.

### Validation layer 3 — Behavioral comparison
Compare pre/post benchmark summaries to confirm that:
- action transitions are less front-loaded,
- entry_count saturation occurs less abruptly.

---

## 13. Acceptance Criteria

This design is successful when implementation can achieve all of the following:
- add actions no longer occur on nearly every consecutive same-direction bar,
- add behavior requires both freshness and cadence eligibility,
- reversal behavior remains intact,
- max add count is still respected,
- benchmark summaries become more behaviorally plausible.

---

## 14. Recommendation

Implement add gating in two explicit layers:
1. `min_bars_between_adds`
2. fresh actionable trigger requirement

Do not attempt more advanced scaling logic until these two simple constraints are measured. They are the highest-value behavioral correction for the current system.
