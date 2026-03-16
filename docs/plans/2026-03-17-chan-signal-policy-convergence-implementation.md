# Chan Signal Policy Convergence Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Reduce signal drift between the original Chan strategy and the migrated Chan implementation by selectively porting the highest-impact missing policy rules into the migration repo’s signal-policy layer, then re-running parity tests to measure improvement.

**Architecture:** Keep `chan_core` unchanged for this pass and focus changes on `chan_adapter` policy behavior. Convergence should happen through small, measurable changes to `signal_provider.py` and, if still needed, `mapper.py`, with parity tests providing evidence after each step.

**Tech Stack:** Python, pytest, parity regression tests, policy-layer refactors, deterministic fixture-based comparisons

---

### Task 1: Add current mismatch baseline assertions to parity suite

**Files:**
- Modify: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Add a baseline-oriented test utility or assertion that captures current mismatch scenarios explicitly.
The goal is to ensure later improvements can be measured against known failing cases.

Example direction:
- mark or record the five currently observed mismatch windows
- expose mismatch count clearly in test output

**Step 2: Run test to verify it fails or highlights current mismatch baseline**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: parity suite should clearly expose current mismatch baseline

**Step 3: Write minimal implementation**

Add helper assertions/reporting so mismatch reduction can be measured after each policy change.
Do not hide parity failures.

**Step 4: Run test to verify it behaves as intended**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: meaningful baseline reporting

**Step 5: Commit**

```bash
git add tests/parity/test_chan_signal_parity.py
git commit -m "test: add parity mismatch baseline reporting"
```

---

### Task 2: Port price-buffer signal gating into migrated policy layer

**Files:**
- Modify: `src/hummingbot_chan/chan_adapter/signal_provider.py`
- Possibly modify: `src/hummingbot_chan/chan_adapter/mapper.py`
- Test: `tests/chan_adapter/test_signal_provider.py`
- Test: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Add tests showing that signals only become actionable when current price crosses the expected buy/sell point buffer threshold, mirroring the original strategy behavior.

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: FAIL or unchanged mismatch output before logic is ported

**Step 3: Write minimal implementation**

Port the original strategy’s price-buffer behavior into the migrated policy layer.
Prefer implementing this in `signal_provider.py` so decision ordering remains clear.

**Step 4: Run test to verify it passes or improves parity**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: provider tests pass and parity mismatch count decreases or changes meaningfully

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/signal_provider.py src/hummingbot_chan/chan_adapter/mapper.py tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py
git commit -m "feat: port price buffer logic into chan signal policy"
```

---

### Task 3: Port zhongshu breakout fallback logic

**Files:**
- Modify: `src/hummingbot_chan/chan_adapter/signal_provider.py`
- Test: `tests/chan_adapter/test_signal_provider.py`
- Test: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Add tests covering the case where no recent actionable buy/sell point fires, but the latest zhongshu breakout should still produce a directional signal.

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: FAIL or unchanged parity mismatch before breakout fallback is added

**Step 3: Write minimal implementation**

Port the original zhongshu breakout fallback into the migrated signal policy ordering.
Ensure it happens after stronger point-based rules.

**Step 4: Run test to verify it passes or improves parity**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: provider tests pass and parity mismatch count decreases or shifts clearly

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/signal_provider.py tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py
git commit -m "feat: add zhongshu breakout fallback to chan signal policy"
```

---

### Task 4: Port final bi-direction fallback

**Files:**
- Modify: `src/hummingbot_chan/chan_adapter/signal_provider.py`
- Test: `tests/chan_adapter/test_signal_provider.py`
- Test: `tests/parity/test_chan_signal_parity.py`

**Step 1: Write the failing test**

Add tests covering the case where point-based logic and zhongshu breakout do not fire, but the latest bi direction should produce the fallback directional signal.

**Step 2: Run test to verify it fails**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: FAIL or unchanged mismatch output before fallback is added

**Step 3: Write minimal implementation**

Add the final bi-direction fallback to the migrated signal policy.
This should remain clearly lower-priority than stronger rules.

**Step 4: Run test to verify it passes or improves parity**

Run: `pytest tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py -q`
Expected: provider tests pass and parity mismatch count improves further

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/signal_provider.py tests/chan_adapter/test_signal_provider.py tests/parity/test_chan_signal_parity.py
git commit -m "feat: add final bi-direction fallback to chan signal policy"
```

---

### Task 5: Decide whether mapper should be simplified or policy moved fully upward

**Files:**
- Modify: `src/hummingbot_chan/chan_adapter/mapper.py`
- Possibly modify: `src/hummingbot_chan/chan_adapter/signal_provider.py`
- Test: `tests/chan_adapter/test_mapper.py`

**Step 1: Write the failing test**

Add a test that enforces the intended responsibility boundary:
- mapper should remain a basic mapping helper,
- signal ordering and strategic fallbacks should live in the provider.

**Step 2: Run test to verify it fails or exposes ambiguity**

Run: `pytest tests/chan_adapter/test_mapper.py -q`
Expected: FAIL or ambiguous behavior before responsibility cleanup

**Step 3: Write minimal implementation**

Simplify or clarify mapper responsibilities if needed so policy logic is not split confusingly between mapper and provider.

**Step 4: Run test to verify it passes**

Run: `pytest tests/chan_adapter/test_mapper.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/chan_adapter/mapper.py src/hummingbot_chan/chan_adapter/signal_provider.py tests/chan_adapter/test_mapper.py
git commit -m "refactor: clarify chan mapper versus policy responsibilities"
```

---

### Task 6: Re-run parity suite and capture mismatch reduction

**Files:**
- Modify: `tests/parity/test_chan_signal_parity.py`

**Step 1: Update parity reporting**

Ensure the suite now clearly reports:
- which scenarios still mismatch,
- how many mismatches remain,
- reference vs candidate signals.

**Step 2: Run parity suite**

Run: `pytest tests/parity/test_chan_signal_parity.py -q`
Expected: fewer mismatches than baseline, or clearly documented unchanged cases

**Step 3: Commit**

```bash
git add tests/parity/test_chan_signal_parity.py
git commit -m "test: update parity reporting after signal policy convergence"
```

---

### Task 7: Add short convergence summary to README and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document briefly:
- that migrated Chan signal policy has been converged toward original behavior in selected areas,
- which policy rules are now ported,
- that parity tests remain the source of truth for behavioral drift.

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes, with parity results honestly reflecting remaining drift if any exists.

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: summarize chan signal policy convergence"
```

---

## Final Verification Checklist

Before claiming convergence work is complete, verify with fresh evidence that:
- price-buffer logic is ported,
- zhongshu breakout fallback is ported,
- final bi-direction fallback is ported,
- parity mismatch count is re-measured against baseline,
- mapper/provider responsibilities are clearer,
- full suite runs successfully,
- any remaining mismatches are reported honestly.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite runs with updated parity evidence
