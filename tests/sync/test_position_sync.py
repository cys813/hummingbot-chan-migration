from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.sync.position_sync import PositionSyncService


def test_position_sync_updates_store_from_adapter():
    adapter = MockPerpAdapter(
        symbol="BTC-USDT", initial_side="LONG", initial_size=1.0, initial_price=50000.0
    )
    store = StateStore()
    service = PositionSyncService(adapter=adapter, store=store)

    service.sync()
    position_state = store.get_position_state()

    assert position_state.symbol == "BTC-USDT"
    assert position_state.is_synced is True
    assert position_state.source == "exchange"
