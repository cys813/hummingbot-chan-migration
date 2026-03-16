from typing import Optional, Any
from dataclasses import dataclass
from hummingbot_chan.strategy.mode import TradingMode
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.events.translator import EventTranslator
from hummingbot_chan.events.handlers import EventHandler


@dataclass
class RuntimeBinding:
    symbol: str
    mode: TradingMode
    adapter: Optional[PerpAdapter] = None
    event_translator: Optional[EventTranslator] = None
    event_handler: Optional[EventHandler] = None
    connector: Optional[Any] = None

    def is_paper_mode(self) -> bool:
        return self.mode == TradingMode.PAPER

    def is_live_mode(self) -> bool:
        return self.mode == TradingMode.LIVE

    def is_simulated_mode(self) -> bool:
        return self.mode == TradingMode.SIMULATED
