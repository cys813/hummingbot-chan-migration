from abc import ABC, abstractmethod
from typing import Optional
from hummingbot_chan.signal_engine.contract import ChanSignalContract


class SignalBridge(ABC):
    """Abstract base class for signal bridges.

    A bridge is responsible for fetching signals from an external source
    (file, API, queue, etc.) and returning them as ChanSignalContract objects.
    """

    @abstractmethod
    def fetch_signal(self) -> Optional[ChanSignalContract]:
        """Fetch a signal from the bridge source.

        Returns:
            ChanSignalContract if a valid signal is available,
            None if no signal is available or the source is unreachable.
        """
        pass
