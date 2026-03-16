from dataclasses import dataclass
from typing import Optional
from hummingbot_chan.signal_engine.base import SignalPayload
from hummingbot_chan.state.models import PositionState, OrderState, StrategyRuntimeState


@dataclass
class DecisionContext:
    signal_state: Optional[SignalPayload]
    position_state: PositionState
    order_state: Optional[OrderState]
    runtime_state: Optional[StrategyRuntimeState]
    symbol: str
    now_ts: int
