import time
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import PositionState, PositionSource


class PositionSyncService:
    def __init__(self, adapter: PerpAdapter, store: StateStore):
        self.adapter = adapter
        self.store = store

    def sync(self):
        exchange_position = self.adapter.fetch_position()
        position_state = PositionState(
            symbol=exchange_position.symbol,
            side=exchange_position.side,
            size=exchange_position.size,
            entry_price=exchange_position.entry_price,
            is_synced=exchange_position.is_synced,
            source=PositionSource.EXCHANGE,
            last_update_timestamp=int(time.time()),
        )
        self.store.save_position_state(position_state)
