"""Tests for position-aware action semantics."""

import pytest
from hummingbot_chan.hb_integration.position_action_semantics import (
    EffectiveSide,
    PositionActionResolver,
    PositionAwareActionType,
    PositionAwareState,
    TransitionRecord,
)


def test_position_aware_state_defaults_to_flat():
    """Test that PositionAwareState defaults to flat."""
    state = PositionAwareState()
    assert state.effective_side == EffectiveSide.FLAT
    assert state.entry_count == 0
    assert state.last_signal is None


def test_position_aware_state_can_add():
    """Test can_add logic."""
    state = PositionAwareState(max_adds=3)
    assert state.can_add() is True
    state.entry_count = 3
    assert state.can_add() is False


def test_position_aware_state_reset():
    """Test state reset."""
    state = PositionAwareState()
    state.effective_side = EffectiveSide.LONG
    state.entry_count = 2
    state.last_signal = "LONG"
    state.reset()
    assert state.effective_side == EffectiveSide.FLAT
    assert state.entry_count == 0
    assert state.last_signal is None


def test_position_aware_action_types():
    """Test that all action types are defined."""
    assert PositionAwareActionType.ENTER_LONG.value == "ENTER_LONG"
    assert PositionAwareActionType.ENTER_SHORT.value == "ENTER_SHORT"
    assert PositionAwareActionType.ADD_LONG.value == "ADD_LONG"
    assert PositionAwareActionType.ADD_SHORT.value == "ADD_SHORT"
    assert PositionAwareActionType.HOLD.value == "HOLD"
    assert PositionAwareActionType.REVERSE_TO_LONG.value == "REVERSE_TO_LONG"
    assert PositionAwareActionType.REVERSE_TO_SHORT.value == "REVERSE_TO_SHORT"


def test_transition_record():
    """Test TransitionRecord creation."""
    record = TransitionRecord(
        bar_index=10,
        raw_signal="LONG",
        previous_side=EffectiveSide.FLAT,
        action=PositionAwareActionType.ENTER_LONG,
        new_side=EffectiveSide.LONG,
        entry_count=1,
    )
    assert record.bar_index == 10
    assert record.raw_signal == "LONG"
    assert record.action == PositionAwareActionType.ENTER_LONG


def test_resolver_initial_state():
    """Test resolver starts in flat state."""
    resolver = PositionActionResolver()
    assert resolver.state.effective_side == EffectiveSide.FLAT
    assert resolver.state.entry_count == 0
    assert len(resolver.transition_history) == 0


def test_resolver_reset():
    """Test resolver reset."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    assert resolver.state.effective_side == EffectiveSide.LONG
    resolver.reset()
    assert resolver.state.effective_side == EffectiveSide.FLAT
    assert len(resolver.transition_history) == 0


def test_flat_long_enter():
    """Test FLAT + LONG -> ENTER_LONG."""
    resolver = PositionActionResolver()
    action = resolver.resolve("LONG", bar_index=0)
    assert action == PositionAwareActionType.ENTER_LONG
    assert resolver.state.effective_side == EffectiveSide.LONG
    assert resolver.state.entry_count == 1


def test_flat_short_enter():
    """Test FLAT + SHORT -> ENTER_SHORT."""
    resolver = PositionActionResolver()
    action = resolver.resolve("SHORT", bar_index=0)
    assert action == PositionAwareActionType.ENTER_SHORT
    assert resolver.state.effective_side == EffectiveSide.SHORT
    assert resolver.state.entry_count == 1


def test_flat_hold():
    """Test FLAT + HOLD -> HOLD."""
    resolver = PositionActionResolver()
    action = resolver.resolve("HOLD", bar_index=0)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.effective_side == EffectiveSide.FLAT


def test_long_long_hold_without_fresh_actionable():
    """Test LONG + same-direction without fresh actionable -> HOLD."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("LONG", bar_index=1, is_fresh_actionable=False)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.entry_count == 1


def test_long_long_add_with_fresh_actionable():
    """Test LONG + fresh actionable LONG -> ADD_LONG."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("LONG", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_LONG
    assert resolver.state.entry_count == 2


def test_short_short_hold_without_fresh_actionable():
    """Test SHORT + same-direction without fresh actionable -> HOLD."""
    resolver = PositionActionResolver()
    resolver.resolve("SHORT", bar_index=0)
    action = resolver.resolve("SHORT", bar_index=1, is_fresh_actionable=False)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.entry_count == 1


def test_short_short_add_with_fresh_actionable():
    """Test SHORT + fresh actionable SHORT -> ADD_SHORT."""
    resolver = PositionActionResolver()
    resolver.resolve("SHORT", bar_index=0)
    action = resolver.resolve("SHORT", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_SHORT
    assert resolver.state.entry_count == 2


def test_long_short_reverse():
    """Test LONG + opposite signal -> REVERSE_TO_SHORT."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("SHORT", bar_index=1)
    assert action == PositionAwareActionType.REVERSE_TO_SHORT
    assert resolver.state.effective_side == EffectiveSide.SHORT
    assert resolver.state.entry_count == 1


def test_short_long_reverse():
    """Test SHORT + opposite signal -> REVERSE_TO_LONG."""
    resolver = PositionActionResolver()
    resolver.resolve("SHORT", bar_index=0)
    action = resolver.resolve("LONG", bar_index=1)
    assert action == PositionAwareActionType.REVERSE_TO_LONG
    assert resolver.state.effective_side == EffectiveSide.LONG
    assert resolver.state.entry_count == 1


def test_long_hold():
    """Test LONG + HOLD -> HOLD."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("HOLD", bar_index=1)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.effective_side == EffectiveSide.LONG


def test_short_hold():
    """Test SHORT + HOLD -> HOLD."""
    resolver = PositionActionResolver()
    resolver.resolve("SHORT", bar_index=0)
    action = resolver.resolve("HOLD", bar_index=1)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.effective_side == EffectiveSide.SHORT


def test_add_cap_reached():
    """Test that add is blocked when cap is reached."""
    resolver = PositionActionResolver(max_adds=2)
    resolver.resolve("LONG", bar_index=0)
    resolver.resolve("LONG", bar_index=1, is_fresh_actionable=True)
    assert resolver.state.entry_count == 2
    action = resolver.resolve("LONG", bar_index=2, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD
    assert resolver.state.entry_count == 2


def test_transition_history_records():
    """Test that transition history is recorded."""
    resolver = PositionActionResolver()
    resolver.resolve("LONG", bar_index=0)
    resolver.resolve("LONG", bar_index=1, is_fresh_actionable=True)
    resolver.resolve("SHORT", bar_index=2)
    assert len(resolver.transition_history) == 3


def test_get_summary():
    """Test get_summary returns correct state."""
    resolver = PositionActionResolver(max_adds=3)
    resolver.resolve("LONG", bar_index=0)
    summary = resolver.get_summary()
    assert summary["effective_side"] == "LONG"
    assert summary["entry_count"] == 1
    assert summary["last_signal"] == "LONG"
    assert summary["transitions"] == 1


def test_position_aware_state_tracks_last_add_metadata():
    """Test that state tracks last add bar index and direction."""
    state = PositionAwareState()
    assert state.last_add_bar_index is None
    assert state.last_add_direction is None
    state.record_add(10, "LONG")
    assert state.last_add_bar_index == 10
    assert state.last_add_direction == "LONG"


def test_position_aware_state_can_add_with_cadence():
    """Test cadence gating logic."""
    state = PositionAwareState(max_adds=3, min_bars_between_adds=3)
    assert state.can_add_with_cadence(0, "LONG") is True
    state.record_add(0, "LONG")
    assert state.can_add_with_cadence(1, "LONG") is False
    assert state.can_add_with_cadence(2, "LONG") is False
    assert state.can_add_with_cadence(3, "LONG") is True


def test_position_aware_state_cadence_resets_on_direction_change():
    """Test that cadence allows add when direction changes."""
    state = PositionAwareState(max_adds=3, min_bars_between_adds=3)
    state.record_add(0, "LONG")
    assert state.can_add_with_cadence(1, "LONG") is False
    assert state.can_add_with_cadence(1, "SHORT") is True


def test_add_blocked_by_cadence():
    """Test add blocked when min_bars_between_adds not satisfied."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=3)
    resolver.resolve("LONG", bar_index=0)
    resolver.resolve("LONG", bar_index=1, is_fresh_actionable=True)
    action = resolver.resolve("LONG", bar_index=2, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD


def test_add_allowed_after_cadence():
    """Test add allowed after min_bars_between_adds satisfied."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=3)
    resolver.resolve("LONG", bar_index=0)
    resolver.resolve("LONG", bar_index=1, is_fresh_actionable=True)
    action = resolver.resolve("LONG", bar_index=4, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_LONG


def test_add_requires_fresh_actionable():
    """Test add blocked without fresh actionable trigger."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=1)
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("LONG", bar_index=2, is_fresh_actionable=False)
    assert action == PositionAwareActionType.HOLD


def test_add_allowed_with_fresh_actionable_and_cadence():
    """Test add allowed with both fresh actionable and cadence satisfied."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=2)
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("LONG", bar_index=3, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_LONG


def test_reversal_unaffected_by_add_cadence():
    """Test reversal still works regardless of add cadence."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=10)
    resolver.resolve("LONG", bar_index=0)
    action = resolver.resolve("SHORT", bar_index=1)
    assert action == PositionAwareActionType.REVERSE_TO_SHORT


def test_add_cadence_short_direction():
    """Test add cadence works for SHORT direction."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=3)
    resolver.resolve("SHORT", bar_index=0)
    resolver.resolve("SHORT", bar_index=1, is_fresh_actionable=True)
    action = resolver.resolve("SHORT", bar_index=2, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD
    action = resolver.resolve("SHORT", bar_index=5, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_SHORT


def test_resolver_accepts_min_bars_between_adds():
    """Test resolver accepts min_bars_between_adds parameter."""
    resolver = PositionActionResolver(max_adds=5, min_bars_between_adds=5)
    assert resolver.state.min_bars_between_adds == 5
