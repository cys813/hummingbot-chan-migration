from hummingbot_chan.decision.action_types import ActionType


def test_action_type_enum_values():
    assert ActionType.OPEN_LONG.value == "OPEN_LONG"
    assert ActionType.OPEN_SHORT.value == "OPEN_SHORT"
    assert ActionType.CLOSE_LONG.value == "CLOSE_LONG"
    assert ActionType.CLOSE_SHORT.value == "CLOSE_SHORT"
    assert ActionType.NO_ACTION.value == "NO_ACTION"


def test_action_type_is_open():
    assert ActionType.OPEN_LONG.is_open() is True
    assert ActionType.OPEN_SHORT.is_open() is True
    assert ActionType.CLOSE_LONG.is_open() is False
    assert ActionType.CLOSE_SHORT.is_open() is False
    assert ActionType.NO_ACTION.is_open() is False


def test_action_type_is_close():
    assert ActionType.CLOSE_LONG.is_close() is True
    assert ActionType.CLOSE_SHORT.is_close() is True
    assert ActionType.OPEN_LONG.is_close() is False
    assert ActionType.OPEN_SHORT.is_close() is False
    assert ActionType.NO_ACTION.is_close() is False


def test_action_type_requires_position():
    assert ActionType.CLOSE_LONG.requires_position() is True
    assert ActionType.CLOSE_SHORT.requires_position() is True
    assert ActionType.OPEN_LONG.requires_position() is False
    assert ActionType.OPEN_SHORT.requires_position() is False
    assert ActionType.NO_ACTION.requires_position() is False
