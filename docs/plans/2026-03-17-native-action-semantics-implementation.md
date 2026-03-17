# Native Action Semantics Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement a minimal action-semantics layer that deduplicates repeated same-direction signals in the native path, emits only meaningful action transitions, and makes runtime outputs more suitable for eventual execution integration.

**Architecture:** Keep the current native signal-generation path intact, but add a lightweight transition layer that converts directional signal outputs into deduplicated execution-intent events. The first pass should stay intentionally small: dedupe repeated signals, detect direction changes, and separate signal counts from transition counts.

**Tech Stack:** Python, dataclasses/enums, pytest, native runtime modules, deterministic replay tests

---

### Task 1: Add action-semantics types and transition model

**Files:**
- Create: `src/hummingbot_chan/hb_integration/action_semantics.py`
- Test: `tests/hb_integration/test_action_semantics.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.action_semantics import ActionTransition, NativeActionType


def test_action_transition_model_exists():
    transition = ActionTransition(action=NativeActionType.ENTER_LONG, current_signal="LONG", previous_signal=None, bar_index=10, reason="first long")
    assert transition.action == NativeActionType.ENTER_LONG
    assert transition.bar_index == 10
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_action_semantics.py -q`
Expected: FAIL because file does not exist yet

**Step 3: Write minimal implementation**

Add:
- `NativeActionType` enum with at least `ENTER_LONG`, `ENTER_SHORT`, `NO_ACTION`
- `ActionTransition` dataclass with transition metadata

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/action_semantics.py tests/hb_integration/test_action_semantics.py
git commit -m "feat: add native action semantics types"
```

---

### Task 2: Add dedupe/transition resolver logic

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/action_semantics.py`
- Test: `tests/hb_integration/test_action_semantics.py`

**Step 1: Write the failing test**

Add unit tests for transition resolution rules:
- no previous signal + LONG -> `ENTER_LONG`
- LONG + LONG -> `NO_ACTION`
- SHORT + SHORT -> `NO_ACTION`
- LONG + SHORT -> transition emitted
- SHORT + LONG -> transition emitted
- HOLD after LONG -> `NO_ACTION` (first-pass policy)

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_action_semantics.py -q`
Expected: FAIL until transition rules are implemented

**Step 3: Write minimal implementation**

Implement a lightweight resolver that:
- tracks prior effective signal,
- emits deduplicated action transitions,
- keeps HOLD semantics as no new action in this first pass.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/action_semantics.py tests/hb_integration/test_action_semantics.py
git commit -m "feat: add native signal-to-action transition resolver"
```

---

### Task 3: Integrate action semantics into native strategy output

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_native_strategy.py`

**Step 1: Write the failing test**

Add tests showing that `NativeChanStrategy` can:
- keep producing raw signal information,
- but also expose deduplicated action transitions where appropriate.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: FAIL until action semantics are wired into strategy output

**Step 3: Write minimal implementation**

Update native strategy output so the host-facing result can include transition semantics or a transition field alongside the raw signal.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_native_strategy.py
git commit -m "feat: wire action semantics into native strategy output"
```

---

### Task 4: Split signal count from transition count in native bridge results

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_bridge.py`
- Test: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add tests requiring result objects to expose separately:
- `signals_generated`
- `action_transitions`

and ensure repeated same-direction signals do not inflate transition count.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until counts are split and semantics integrated

**Step 3: Write minimal implementation**

Update native bridge/backtest result model so replay runs distinguish raw directional signals from effective action transitions.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py
git commit -m "feat: split native signal count from action transition count"
```

---

### Task 5: Add benchmark-style replay test for repeated directional signals

**Files:**
- Modify: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add a replay scenario where:
- multiple consecutive bars produce the same directional signal,
- the raw signal history grows,
- but action transitions remain stable and low.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until dedupe behavior is reflected in replay outputs

**Step 3: Write minimal implementation**

Use realistic replay behavior to verify action transition dedupe in the native path.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_integration/test_native_engine_flow.py
git commit -m "test: add replay coverage for native action dedupe"
```

---

### Task 6: Update README and manual example to show new semantics

**Files:**
- Modify: `README.md`
- Modify: `tests/hb_integration/test_manual_example.py`

**Step 1: Update docs/tests**

Document that:
- raw signals and action transitions are different concepts,
- native path now reports both,
- repeated same-direction signals do not imply repeated actions.

**Step 2: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_manual_example.py -q`
Expected: PASS

**Step 3: Commit**

```bash
git add README.md tests/hb_integration/test_manual_example.py
git commit -m "docs: explain native action semantics and transition counts"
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
git commit -m "refactor: finalize native action semantics and dedupe"
```

---

## Final Verification Checklist

Before claiming action semantics work is complete, verify with fresh evidence that:
- action transition model exists,
- repeated same-direction signals do not emit repeated transitions,
- opposite-direction changes do emit transitions,
- native replay results distinguish signal count from transition count,
- docs/examples reflect the new semantics,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
