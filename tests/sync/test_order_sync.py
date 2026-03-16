from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.sync.order_sync import OrderSyncService


def test_order_sync_updates_order_state():
    adapter = MockPerpAdapter(symbol="BTC-USDT")
    store = StateStore()
    service = OrderSyncService(adapter=adapter, store=store)

    service.sync()
    order_state = store.get_order_state()

    assert order_state is not None
