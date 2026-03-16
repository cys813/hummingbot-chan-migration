from enum import Enum


class ActionType(Enum):
    """
    Explicit action types for the strategy.
    Replaces ambiguous string actions with type-safe enum.
    """

    OPEN_LONG = "OPEN_LONG"
    OPEN_SHORT = "OPEN_SHORT"
    CLOSE_LONG = "CLOSE_LONG"
    CLOSE_SHORT = "CLOSE_SHORT"
    NO_ACTION = "NO_ACTION"

    def is_open(self) -> bool:
        return self in (ActionType.OPEN_LONG, ActionType.OPEN_SHORT)

    def is_close(self) -> bool:
        return self in (ActionType.CLOSE_LONG, ActionType.CLOSE_SHORT)

    def requires_position(self) -> bool:
        """Whether this action requires an existing position."""
        return self.is_close()

    def __str__(self) -> str:
        return self.value
