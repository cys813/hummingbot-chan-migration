import time
from typing import Tuple, Optional
from hummingbot_chan.signal_engine.contract import ChanSignalContract


class SignalValidator:
    SUPPORTED_SIGNALS = {"LONG", "SHORT", "FLAT", "HOLD"}
    SUPPORTED_VERSIONS = {"1"}

    def __init__(self, expected_symbol: str, max_age_seconds: int = 60):
        self.expected_symbol = expected_symbol
        self.max_age_seconds = max_age_seconds

    def validate(self, payload: ChanSignalContract) -> Tuple[bool, Optional[str]]:
        if payload.signal not in self.SUPPORTED_SIGNALS:
            return False, f"unsupported signal: {payload.signal}"

        if payload.symbol != self.expected_symbol:
            return (
                False,
                f"symbol mismatch: expected {self.expected_symbol}, got {payload.symbol}",
            )

        if payload.version not in self.SUPPORTED_VERSIONS:
            return False, f"unsupported version: {payload.version}"

        now = int(time.time())
        age = now - payload.timestamp
        if age > self.max_age_seconds:
            return False, f"signal stale: {age}s old (max {self.max_age_seconds}s)"

        return True, None
