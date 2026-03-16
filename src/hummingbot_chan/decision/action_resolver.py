from hummingbot_chan.signal_engine.base import Signal
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.state.models import PositionSide


class ActionResolver:
    def resolve(self, context: DecisionContext) -> ActionType:
        signal = context.signal_state.signal if context.signal_state else None
        position_state = context.position_state
        side = position_state.side
        size = position_state.size

        if signal in (Signal.LONG, Signal.SHORT):
            if side == PositionSide.FLAT or size == 0:
                return (
                    ActionType.OPEN_LONG
                    if signal == Signal.LONG
                    else ActionType.OPEN_SHORT
                )
            elif side == PositionSide.LONG and signal == Signal.SHORT:
                return ActionType.CLOSE_LONG
            elif side == PositionSide.SHORT and signal == Signal.LONG:
                return ActionType.CLOSE_SHORT
            else:
                return ActionType.NO_ACTION
        elif signal == Signal.FLAT:
            if side != PositionSide.FLAT and size > 0:
                return (
                    ActionType.CLOSE_LONG
                    if side == PositionSide.LONG
                    else ActionType.CLOSE_SHORT
                )
            else:
                return ActionType.NO_ACTION
        elif signal == Signal.HOLD or signal is None:
            return ActionType.NO_ACTION
        return ActionType.NO_ACTION
