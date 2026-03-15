from datetime import datetime, timezone
from typing import Optional, List
from .base import SignalPayload, Signal


class StubSignalProvider:
    """
    Stub implementation of signal provider for phase 1 testing.
    Can return a fixed signal or cycle through a list.
    Does not place orders; only expresses directional intent.
    """

    def __init__(
        self,
        symbol: str,
        fixed_signal: Optional[Signal] = None,
        cycle_signals: Optional[List[Signal]] = None,
    ):
        self.symbol = symbol
        self.fixed_signal = fixed_signal
        self.cycle_signals = cycle_signals or []
        self._cycle_index = 0

    def get_signal(self) -> SignalPayload:
        now = datetime.now(timezone.utc)
        if self.cycle_signals:
            signal = self.cycle_signals[self._cycle_index % len(self.cycle_signals)]
            self._cycle_index += 1
        else:
            signal = self.fixed_signal or Signal.HOLD
        return SignalPayload(
            symbol=self.symbol, timestamp=now, signal=signal, reason="stub"
        )
