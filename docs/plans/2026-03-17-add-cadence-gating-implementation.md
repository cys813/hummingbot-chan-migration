# Add Cadence and Gating Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement disciplined same-direction add rules so the native position-aware action path preserves add-to-position capability while reducing rapid max-level saturation across consecutive bars.

**Architecture:** Extend the existing position-aware semantics layer with explicit cadence and freshness gates for add actions. The first implementation pass should remain small and measurable: add spacing between adds, require fresh actionable conditions, and preserve reversal behavior unchanged.

**Tech Stack:** Python, pytest, dataclasses, stateful transition logic, native replay benchmarking

---

### Task 1: Extend position-aware state with add-cadence tracking

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

Add tests for new state fields such as:
- `last_add_bar_index`
- `last_add_direction`

Example:

```python
from hummingbot_chan.hb_integration.position_action_semantics import PositionAwareState


def test_position_aware_state_tracks_last_add_metadata():
    state = PositionAwareState()
    assert state.last_add_bar_index is None
    assert state.last_add_direction is None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL until state fields are added

**Step 3: Write minimal implementation**

Extend the position-aware state with add-tracking metadata needed for cadence control.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: track add cadence metadata in position state"
```

---

### Task 2: Add `min_bars_between_adds` gating rule

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

Add tests covering:
- add blocked when same-direction add occurs too soon after the last add
- add allowed once enough bars have passed

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL until cadence rule exists

**Step 3: Write minimal implementation**

Introduce `min_bars_between_adds` (default e.g. 3) into resolver/config and use it to gate `ADD_LONG` / `ADD_SHORT`.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: add minimum bar spacing for same-direction adds"
```

---

### Task 3: Tighten fresh-actionable gating for add semantics

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

Add tests ensuring:
- same-direction signal without fresh actionable context -> `HOLD`
- same-direction signal with fresh actionable context + spacing satisfied -> `ADD_*`

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL until fresh-actionable rule is fully enforced for adds

**Step 3: Write minimal implementation**

Update add decision logic so same-direction add requires both:
- fresh actionable condition
- add cadence eligibility

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: require fresh actionable trigger for add semantics"
```

---

### Task 4: Wire new add-gating semantics into native strategy/native bridge

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_strategy.py`
- Test: `tests/hb_integration/test_native_bridge.py`

**Step 1: Write the failing test**

Add tests showing the native path now respects:
- capped adds,
- min bar spacing,
- fresh trigger gating,
- while still allowing reversal behavior.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_strategy.py tests/hb_integration/test_native_bridge.py -q`
Expected: FAIL until new semantics are wired through the runtime path

**Step 3: Write minimal implementation**

Plumb add-cadence configuration and semantics through native strategy and bridge layers.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py tests/hb_integration/test_native_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_strategy.py tests/hb_integration/test_native_bridge.py
git commit -m "feat: wire add cadence and fresh-trigger gating into native runtime path"
```

---

### Task 5: Add replay benchmark-style test for add saturation behavior

**Files:**
- Modify: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add a benchmark-style replay test that demonstrates:
- repeated same-direction bars no longer produce immediate max-level saturation,
- add count grows more gradually,
- transition count is still meaningful,
- reversals are unaffected.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until replay path reflects new cadence behavior

**Step 3: Write minimal implementation**

Use replay assertions to verify that add actions are less front-loaded than before.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_integration/test_native_engine_flow.py
git commit -m "test: add replay coverage for add cadence and gating"
```

---

### Task 6: Re-run benchmark and expose improved metrics in docs/examples

**Files:**
- Modify: `README.md`
- Modify: `tests/hb_integration/test_manual_example.py`

**Step 1: Update docs/tests**

Document:
- that add actions are now constrained by both spacing and freshness,
- expected behavior of `entry_count` under replay,
- distinction between raw signal frequency and add transition frequency.

**Step 2: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_manual_example.py -q`
Expected: PASS

**Step 3: Commit**

```bash
git add README.md tests/hb_integration/test_manual_example.py
git commit -m "docs: explain add cadence and gating behavior"
```

---

### Task 7: Run full verification

**Step 1: Run full suite**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 2: Commit final cleanup if needed**

```bash
git add .
git commit -m "refactor: finalize add cadence and gating behavior"
```

---

## Final Verification Checklist

Before claiming add cadence work is complete, verify with fresh evidence that:
- same-direction adds require both cadence eligibility and fresh trigger eligibility,
- adds no longer saturate to max level immediately on consecutive bars,
- reversal semantics remain intact,
- benchmark/replay output reflects more disciplined scaling behavior,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
