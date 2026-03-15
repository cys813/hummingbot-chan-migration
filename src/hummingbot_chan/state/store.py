from typing import Optional
from .models import SignalState, PositionState, OrderState, StrategyRuntimeState


class StateStore:
    """
    Central store for strategy state. Keeps state in memory.
    In future could be extended for persistence or snapshotting.
    """

    def __init__(self):
        self._signal_state: Optional[SignalState] = None
        self._position_state: Optional[PositionState] = None
        self._order_state: Optional[OrderState] = None
        self._runtime_state: Optional[StrategyRuntimeState] = None

    def save_signal_state(self, state: SignalState):
        self._signal_state = state

    def get_signal_state(self) -> Optional[SignalState]:
        return self._signal_state

    def save_position_state(self, state: PositionState):
        self._position_state = state

    def get_position_state(self) -> Optional[PositionState]:
        return self._position_state

    def save_order_state(self, state: OrderState):
        self._order_state = state

    def get_order_state(self) -> Optional[OrderState]:
        return self._order_state

    def save_runtime_state(self, state: StrategyRuntimeState):
        self._runtime_state = state

    def get_runtime_state(self) -> Optional[StrategyRuntimeState]:
        return self._runtime_state
