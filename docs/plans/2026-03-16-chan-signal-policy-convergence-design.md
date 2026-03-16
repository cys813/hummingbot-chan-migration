# Chan Signal Policy Convergence Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the next convergence phase for reducing signal drift between the original Chan strategy in `/home/cys/projects/crypto-quant-system` and the migrated Chan core inside `/home/cys/projects/hummingbot-chan-migration`, focusing specifically on the signal-policy layer rather than reworking the already migrated structural analysis core.

**Architecture:** Treat the migrated `chan_core` as structurally sound enough for now and focus on reconciling the final decision policy that maps structural outputs into directional signals. The convergence work will selectively port missing policy rules from the original `ChanTheoryStrategy.generate_signals()` into the migration repo’s `chan_adapter` layer while preserving the migration repo’s cleaner execution architecture.

**Tech Stack:** Python, pytest, pandas, parity regression tests, adapter/policy refactors, structured drift reduction

---

## 1. Why Convergence Work Is Needed Now

Signal parity testing has already established an important fact:
- the migrated Chan implementation runs,
- the structural analysis core appears functional,
- but the final signal outputs still drift from the original strategy.

Current parity evidence shows multiple windows where:
- original strategy outputs `LONG` or `SHORT`,
- migrated candidate outputs `HOLD`.

This pattern strongly suggests the main problem is no longer structural recognition parity.
It is signal-policy incompleteness.

---

## 2. What Is Meant by “Signal Policy” Here

Signal policy is the layer that turns:
- fractals,
- bis,
- zhongshu,
- beili,
- buy/sell points,
- current price,
- and recent-window context

into a final directional output such as:
- `LONG`
- `SHORT`
- `HOLD`

In the original system, much of that logic lives inside:
- `ChanTheoryStrategy.generate_signals()`

In the migration repo, the equivalent logic is currently spread across:
- `chan_adapter/mapper.py`
- `chan_adapter/signal_provider.py`

---

## 3. Known Drift Sources Already Identified

Parity work has already highlighted the most likely causes of mismatch.

### 3.1 Mapper is too conservative
The migrated mapper often returns no signal (`HOLD`) where the original strategy would produce a directional outcome.

### 3.2 Missing price-buffer logic
The original strategy uses price buffer thresholds around buy/sell point prices.
This affects whether a structural point becomes an actionable directional signal.

### 3.3 Missing zhongshu breakout fallback
The original strategy uses additional signal rules based on breakouts beyond the latest zhongshu range.

### 3.4 Missing final bi-direction fallback
The original strategy uses the latest bi direction as a final fallback when stronger signal criteria are absent.

These are the best first candidates for convergence work.

---

## 4. Convergence Principle

The goal is **not** to blindly copy the original `generate_signals()` method wholesale into the new repo.

Instead, the goal is to:
- identify the minimum missing policy rules,
- port them into the new adapter/policy layer,
- preserve the migration repo’s cleaner separation of analysis core vs execution host,
- use parity tests to validate whether drift decreases.

This should be treated as controlled convergence, not regression into the original monolithic strategy host design.

---

## 5. Proposed Policy Layer Refactor

Current adapter responsibilities are somewhat blurred:
- `mapper.py` performs point-to-signal reduction,
- `signal_provider.py` performs analysis + some signal reasoning.

### Recommendation
Introduce a clearer internal policy boundary, even if implementation stays lightweight at first.

### Suggested conceptual split
- `chan_core` -> structural analysis only
- `chan_policy` or expanded `signal_provider` -> policy decision logic
- `mapper` -> basic point normalization only

If a separate `chan_policy` module feels too heavy right now, the same design can be realized by making `signal_provider.py` the main policy layer and keeping `mapper.py` intentionally dumb.

---

## 6. Recommended Convergence Order

### Phase A — Restore high-impact missing rules first
These are likely to reduce most `HOLD` mismatches.

#### Rule 1: Price-buffer gating
Restore logic equivalent to:
- buy point actionable only when current price exceeds buy trigger plus buffer
- sell point actionable only when current price falls below sell trigger minus buffer

#### Rule 2: Zhongshu breakout fallback
Restore logic that emits directional signal when price breaks outside the latest zhongshu with appropriate conditions.

#### Rule 3: Final bi-direction fallback
Restore the final fallback that uses the latest bi direction when no higher-priority rule fires.

### Phase B — Add secondary weighting logic if still needed
#### Rule 4: Beili/divergence-informed preference
Bring back divergence-related influence only after the three higher-impact rules have been tested.

This keeps the convergence work focused and measurable.

---

## 7. Where Each Rule Should Live

### 7.1 Price buffer logic
Should likely live in `signal_provider.py`, because it depends on:
- current price,
- recent buy/sell points,
- recency window,
- and overall signal decision ordering.

### 7.2 Zhongshu breakout fallback
Should also live in `signal_provider.py`, because it requires access to:
- latest zhongshu,
- current price,
- and context of earlier rules.

### 7.3 Final bi-direction fallback
Should live in `signal_provider.py`, because it is an ordered fallback after other signal-generation rules fail.

### 7.4 Mapper responsibilities after convergence
`mapper.py` should remain a smaller utility that maps buy/sell point types into directional categories, but should not own the full strategic decision hierarchy.

---

## 8. Suggested Refactoring Direction

### Option A — Keep existing files, sharpen responsibilities
- `mapper.py` becomes simple and narrow
- `signal_provider.py` becomes the main policy engine

### Option B — Add a dedicated policy module
For example:
- `src/hummingbot_chan/chan_adapter/policy.py`

This module would encode:
- buy/sell point evaluation,
- price buffers,
- zhongshu breakout fallback,
- final bi fallback,
- optional divergence weighting.

### Recommendation
Start with **Option A** unless complexity becomes unwieldy.
The codebase has enough moving parts already; one more module should only be added if it clearly improves clarity.

---

## 9. Validation Strategy

Each convergence step should be validated through parity tests, not intuition.

### Required workflow
1. add/port one rule,
2. run parity tests,
3. compare mismatch count and scenarios,
4. keep or revise based on evidence.

### Success criteria for each convergence step
- mismatch count decreases, or
- mismatch shifts become explainable and acceptable.

This is an evidence-driven convergence loop.

---

## 10. What Not To Do

### Do not copy the original strategy host wholesale
Do not reintroduce:
- `BaseStrategy`
- old exchange dependencies
- old runtime/execution logic
- old `on_tick` loop

### Do not skip parity after policy edits
Every convergence patch should be followed by parity measurement.

### Do not assume structural parity implies signal parity
Those are different layers; the current evidence already proves this.

---

## 11. Suggested File Touches for Convergence Phase

### Likely modified files
- `src/hummingbot_chan/chan_adapter/mapper.py`
- `src/hummingbot_chan/chan_adapter/signal_provider.py`
- `tests/parity/test_chan_signal_parity.py`
- `tests/chan_adapter/test_signal_provider.py`
- possibly `tests/chan_adapter/test_mapper.py`

### Optional new file
- `src/hummingbot_chan/chan_adapter/policy.py`

Only add this if the policy logic becomes too large or unclear inside `signal_provider.py`.

---

## 12. Acceptance Criteria

The convergence design is considered successful when implementation can:
- reintroduce the highest-impact missing signal-policy rules,
- reduce the number of parity mismatches versus the original strategy,
- keep the migration repo’s structural separation intact,
- avoid re-importing the original runtime host design,
- produce measurable parity evidence after each policy change.

---

## 13. Recommendation

Proceed with a focused convergence pass that ports the following in order:
1. price buffer logic,
2. zhongshu breakout fallback,
3. final bi-direction fallback,
4. divergence-informed weighting only if still necessary.

This is the fastest path to materially reducing drift without undoing the cleaner migration architecture.
