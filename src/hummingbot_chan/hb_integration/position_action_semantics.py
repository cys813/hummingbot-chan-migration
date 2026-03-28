"""Position-aware action semantics for native Chan path.

This module provides position-aware action semantics that distinguish between
entering, adding, holding, and reversing positions.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class PositionAwareActionType(Enum):
    """Position-aware action types.

    These actions represent what to do given the current held state.
    """

    ENTER_LONG = "ENTER_LONG"
    ENTER_SHORT = "ENTER_SHORT"
    ADD_LONG = "ADD_LONG"
    ADD_SHORT = "ADD_SHORT"
    HOLD = "HOLD"
    REVERSE_TO_LONG = "REVERSE_TO_LONG"
    REVERSE_TO_SHORT = "REVERSE_TO_SHORT"


class EffectiveSide(Enum):
    """Effective position side."""

    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


@dataclass
class PositionAwareState:
    """Position-aware state for tracking effective position.

    This state tracks:
    - effective_side: current position side (LONG/SHORT/FLAT)
    - entry_count: number of entries/adds made
    - last_signal: last raw signal received
    - last_action: last position-aware action taken
    - last_add_bar_index: bar index of last add action
    - last_add_direction: direction of last add (LONG/SHORT)
    """

    effective_side: EffectiveSide = EffectiveSide.FLAT
    entry_count: int = 0
    last_signal: Optional[str] = None
    last_action: Optional[PositionAwareActionType] = None
    max_adds: int = 3
    min_bars_between_adds: int = 3
    last_add_bar_index: Optional[int] = None
    last_add_direction: Optional[str] = None

    def can_add(self) -> bool:
        """Check if more positions can be added."""
        return self.entry_count < self.max_adds

    def can_add_with_cadence(self, bar_index: int, direction: str) -> bool:
        """Check if add is allowed based on cadence gating."""
        if not self.can_add():
            return False
        if self.last_add_bar_index is None:
            return True
        if self.last_add_direction != direction:
            return True
        bars_since_last_add = bar_index - self.last_add_bar_index
        return bars_since_last_add >= self.min_bars_between_adds

    def record_add(self, bar_index: int, direction: str):
        """Record an add action for cadence tracking."""
        self.last_add_bar_index = bar_index
        self.last_add_direction = direction
        self.entry_count += 1

    def reset(self):
        """Reset state to flat."""
        self.effective_side = EffectiveSide.FLAT
        self.entry_count = 0
        self.last_signal = None
        self.last_action = None
        self.last_add_bar_index = None
        self.last_add_direction = None


@dataclass
class TransitionRecord:
    """Record of a position-aware transition."""

    bar_index: int
    raw_signal: str
    previous_side: EffectiveSide
    action: PositionAwareActionType
    new_side: EffectiveSide
    entry_count: int


class PositionActionResolver:
    """Resolver for position-aware action transitions.

    This resolver takes raw Chan signals and converts them to
    position-aware actions based on current effective state.
    Supports add cadence gating to prevent rapid position saturation.
    """

    def __init__(self, max_adds: int = 3, min_bars_between_adds: int = 3):
        self.state = PositionAwareState(
            max_adds=max_adds,
            min_bars_between_adds=min_bars_between_adds,
        )
        self.transition_history: list[TransitionRecord] = []

    def reset(self):
        """Reset the resolver state."""
        self.state.reset()
        self.transition_history = []

    def resolve(
        self,
        raw_signal: Optional[str],
        bar_index: int,
        is_fresh_actionable: bool = False,
    ) -> PositionAwareActionType:
        """Resolve a raw signal into a position-aware action.

        Args:
            raw_signal: Raw signal from Chan (LONG/SHORT/HOLD)
            bar_index: Current bar index
            is_fresh_actionable: Whether this signal represents a fresh actionable event

        Returns:
            Position-aware action
        """
        previous_side = self.state.effective_side

        if raw_signal is None or raw_signal == "HOLD":
            action = PositionAwareActionType.HOLD
            self._record_transition(bar_index, raw_signal, previous_side, action)
            return action

        if self.state.effective_side == EffectiveSide.FLAT:
            if raw_signal == "LONG":
                action = PositionAwareActionType.ENTER_LONG
                self.state.effective_side = EffectiveSide.LONG
                self.state.entry_count = 1
            elif raw_signal == "SHORT":
                action = PositionAwareActionType.ENTER_SHORT
                self.state.effective_side = EffectiveSide.SHORT
                self.state.entry_count = 1
            else:
                action = PositionAwareActionType.HOLD

        elif self.state.effective_side == EffectiveSide.LONG:
            if raw_signal == "LONG":
                if is_fresh_actionable and self.state.can_add_with_cadence(
                    bar_index, "LONG"
                ):
                    action = PositionAwareActionType.ADD_LONG
                    self.state.record_add(bar_index, "LONG")
                else:
                    action = PositionAwareActionType.HOLD
            elif raw_signal == "SHORT":
                action = PositionAwareActionType.REVERSE_TO_SHORT
                self.state.effective_side = EffectiveSide.SHORT
                self.state.entry_count = 1
                # Clear add tracking for the new direction
                self.state.last_add_bar_index = None
                self.state.last_add_direction = None
            else:
                action = PositionAwareActionType.HOLD

        elif self.state.effective_side == EffectiveSide.SHORT:
            if raw_signal == "SHORT":
                if is_fresh_actionable and self.state.can_add_with_cadence(
                    bar_index, "SHORT"
                ):
                    action = PositionAwareActionType.ADD_SHORT
                    self.state.record_add(bar_index, "SHORT")
                else:
                    action = PositionAwareActionType.HOLD
            elif raw_signal == "LONG":
                action = PositionAwareActionType.REVERSE_TO_LONG
                self.state.effective_side = EffectiveSide.LONG
                self.state.entry_count = 1
                # Clear add tracking for the new direction
                self.state.last_add_bar_index = None
                self.state.last_add_direction = None
            else:
                action = PositionAwareActionType.HOLD
        else:
            action = PositionAwareActionType.HOLD

        self._record_transition(bar_index, raw_signal, previous_side, action)
        self.state.last_signal = raw_signal
        self.state.last_action = action

        return action

    def _record_transition(
        self,
        bar_index: int,
        raw_signal: Optional[str],
        previous_side: EffectiveSide,
        action: PositionAwareActionType,
    ):
        """Record a transition in history."""
        self.transition_history.append(
            TransitionRecord(
                bar_index=bar_index,
                raw_signal=raw_signal or "NONE",
                previous_side=previous_side,
                action=action,
                new_side=self.state.effective_side,
                entry_count=self.state.entry_count,
            )
        )

    def get_summary(self) -> dict:
        """Get a summary of the current state."""
        return {
            "effective_side": self.state.effective_side.value,
            "entry_count": self.state.entry_count,
            "last_signal": self.state.last_signal,
            "last_action": self.state.last_action.value
            if self.state.last_action
            else None,
            "transitions": len(self.transition_history),
        }
