import json
from pathlib import Path
from typing import Optional

from hummingbot_chan.signal_engine.bridge import SignalBridge
from hummingbot_chan.signal_engine.contract import ChanSignalContract


class FileSignalBridge(SignalBridge):
    """File-based signal bridge that reads signals from a JSON file."""

    def __init__(self, file_path: Path):
        self.file_path = file_path

    def fetch_signal(self) -> Optional[ChanSignalContract]:
        try:
            if not self.file_path.exists():
                return None
            data = json.loads(self.file_path.read_text())
        except (json.JSONDecodeError, OSError):
            return None

        try:
            return ChanSignalContract(
                version=data["version"],
                signal_id=data["signal_id"],
                symbol=data["symbol"],
                signal=data["signal"],
                timestamp=data["timestamp"],
                source=data["source"],
                reason=data.get("reason"),
                confidence=data.get("confidence"),
            )
        except KeyError:
            return None
