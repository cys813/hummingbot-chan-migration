from hummingbot_chan.connectors.lifecycle import OrderLifecycleStatus


def test_order_lifecycle_status_contains_open_and_filled():
    assert OrderLifecycleStatus.OPEN.value == "OPEN"
    assert OrderLifecycleStatus.FILLED.value == "FILLED"
