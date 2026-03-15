from hummingbot_chan.signal_engine.base import Signal


class ActionResolver:
    """
    Resolves target action based on signal and current position state.
    Enforces the phase-1 policy: reverse signals close position only, no auto-flip.
    """

    def resolve(self, signal: Signal, position_state) -> str:
        side = position_state.side
        size = position_state.size

        if signal in (Signal.LONG, Signal.SHORT):
            if side == "FLAT" or size == 0:
                return f"OPEN_{signal.value}"
            elif side == "LONG" and signal == Signal.SHORT:
                return "CLOSE_POSITION"
            elif side == "SHORT" and signal == Signal.LONG:
                return "CLOSE_POSITION"
            else:
                # Same direction signal while positioned -> no action
                return "NO_ACTION"
        elif signal == Signal.FLAT:
            if side != "FLAT" and size > 0:
                return "CLOSE_POSITION"
            else:
                return "NO_ACTION"
        elif signal == Signal.HOLD:
            return "NO_ACTION"
        return "NO_ACTION"
