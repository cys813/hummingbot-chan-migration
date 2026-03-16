from dataclasses import dataclass
from typing import Optional


@dataclass
class ChanSignalContract:
    version: str
    signal_id: str
    symbol: str
    signal: str
    timestamp: int
    source: str
    reason: Optional[str] = None
    confidence: Optional[float] = None
