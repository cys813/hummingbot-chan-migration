# Position-Aware Action Semantics Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement a first position-aware action-semantics layer that can distinguish between entering, adding, holding, and reversing, so the migrated Chan strategy can preserve same-direction add-to-position behavior without degenerating into per-bar action spam.

**Architecture:** Add a position-aware transition module inside the native Hummingbot integration layer. Keep the current native signal-generation pipeline intact, but route its outputs through a richer transition resolver that evaluates current effective side, prior state, add limits, and fresh-action conditions before producing action transitions.

**Tech Stack:** Python, dataclasses/enums, pytest, stateful transition logic, native runtime integration

---

### Task 1: Add position-aware action types and state model

**Files:**
- Create: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.hb_integration.position_action_semantics import PositionAwareActionType, PositionAwareState


def test_position_aware_state_defaults_to_flat():
    state = PositionAwareState()
    assert state.effective_side == "FLAT"
    assert state.entry_count == 0
    assert state.last_signal is None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL because module does not exist yet

**Step 3: Write minimal implementation**

Add:
- `PositionAwareActionType` enum with:
  - `ENTER_LONG`
  - `ENTER_SHORT`
  - `ADD_LONG`
  - `ADD_SHORT`
  - `HOLD`
  - `REVERSE_TO_LONG`
  - `REVERSE_TO_SHORT`
- `PositionAwareState` dataclass with at least:
  - `effective_side`
  - `entry_count`
  - `last_signal`
  - `last_action`

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: add position-aware action types and state"
```

---

### Task 2: Implement transition resolver for enter/hold/reverse rules

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

Add tests for:
- FLAT + LONG -> `ENTER_LONG`
- FLAT + SHORT -> `ENTER_SHORT`
- LONG + SHORT -> `REVERSE_TO_SHORT`
- SHORT + LONG -> `REVERSE_TO_LONG`
- LONG + HOLD -> `HOLD`
- SHORT + HOLD -> `HOLD`

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL until transition resolver exists

**Step 3: Write minimal implementation**

Implement a first resolver that handles:
- flat-entry transitions
- opposite-direction reversal transitions
- hold semantics without implicit exit

Do not add add-to-position logic yet in this task.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: add position-aware enter hold reverse resolver"
```

---

### Task 3: Implement same-direction add logic with cap

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/position_action_semantics.py`
- Test: `tests/hb_integration/test_position_action_semantics.py`

**Step 1: Write the failing test**

Add tests for:
- LONG + fresh actionable LONG + add slots remaining -> `ADD_LONG`
- SHORT + fresh actionable SHORT + add slots remaining -> `ADD_SHORT`
- LONG + same-direction but no fresh action -> `HOLD`
- LONG + add cap reached -> `HOLD`

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: FAIL until add logic exists

**Step 3: Write minimal implementation**

Implement add logic using an explicit first-pass rule:
- same-direction signal can become `ADD_LONG` / `ADD_SHORT`
- only if signal is marked freshly actionable
- and current `entry_count < max_adds`

Keep `max_adds` explicit and configurable.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_position_action_semantics.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/position_action_semantics.py tests/hb_integration/test_position_action_semantics.py
git commit -m "feat: add capped same-direction position add semantics"
```

---

### Task 4: Integrate position-aware semantics into native strategy output

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_strategy.py`
- Test: `tests/hb_integration/test_native_strategy.py`

**Step 1: Write the failing test**

Add tests showing that:
- native strategy still exposes signal info,
- but now also includes position-aware action transition output,
- repeated same-direction signals do not always collapse to generic HOLD,
- add/reverse semantics are available when appropriate.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: FAIL until position-aware semantics are wired into strategy output

**Step 3: Write minimal implementation**

Integrate the position-aware resolver into native strategy output.
The strategy should now track effective state and expose richer actions than plain BUY/SELL/HOLD.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_strategy.py tests/hb_integration/test_native_strategy.py
git commit -m "feat: wire position-aware semantics into native strategy"
```

---

### Task 5: Update native bridge results to include transition history and counts

**Files:**
- Modify: `src/hummingbot_chan/hb_integration/native_bridge.py`
- Test: `tests/hb_integration/test_native_bridge.py`
- Test: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add tests requiring the bridge result to expose:
- `signals_generated`
- `action_transitions`
- `transition_history`
- `last_effective_side`
- maybe `entry_count`

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until bridge result contract is upgraded

**Step 3: Write minimal implementation**

Update native bridge to:
- count raw signals separately from action transitions,
- preserve transition history,
- expose current effective side in summary.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/hb_integration/native_bridge.py tests/hb_integration/test_native_bridge.py tests/hb_integration/test_native_engine_flow.py
git commit -m "feat: expose position-aware transition history in native bridge"
```

---

### Task 6: Add replay scenario covering repeated same-direction signals with add semantics

**Files:**
- Modify: `tests/hb_integration/test_native_engine_flow.py`

**Step 1: Write the failing test**

Add a replay case where:
- same-direction signal appears across multiple bars,
- not every bar becomes a new action,
- but fresh same-direction triggers can produce capped add actions,
- reversal still emits reversal semantics.

**Step 2: Run test to verify it fails**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: FAIL until replay path reflects new semantics

**Step 3: Write minimal implementation**

Use realistic replay behavior to verify that the new action semantics are neither too noisy nor too restrictive.

**Step 4: Run test to verify it passes**

Run: `pytest tests/hb_integration/test_native_engine_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/hb_integration/test_native_engine_flow.py
git commit -m "test: add replay coverage for position-aware action semantics"
```

---

### Task 7: Update docs and run full verification

**Files:**
- Modify: `README.md`
- Modify: `tests/hb_integration/test_manual_example.py`

**Step 1: Update docs/tests**

Document that:
- native path now distinguishes signal direction from action transition,
- add-to-position is supported in capped, position-aware form,
- `HOLD` means no new action, not flatten,
- replay results now report transition semantics.

**Step 2: Run full suite**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md tests/hb_integration/test_manual_example.py
git commit -m "docs: explain position-aware native action semantics"
```

---

## Final Verification Checklist

Before claiming position-aware semantics work is complete, verify with fresh evidence that:
- position-aware action/state models exist,
- flat/hold/reverse transitions work,
- same-direction add logic is capped and not spammy,
- native strategy output includes richer action semantics,
- native bridge reports both signal count and transition history,
- replay scenarios show useful add/reverse behavior,
- full suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && python3 -m pytest -q
```

Expected: full suite passes with zero failures
