import json
from pathlib import Path
from typing import Optional
from hummingbot_chan.signal_engine.file_bridge import FileSignalBridge


def test_file_bridge_reads_json_signal(tmp_path: Path):
    import time

    signal_file = tmp_path / "signal.json"
    signal_file.write_text(
        json.dumps(
            {
                "version": "1",
                "signal_id": "abc",
                "symbol": "BTC-USDT",
                "signal": "LONG",
                "timestamp": int(time.time()),
                "source": "chan",
            }
        )
    )

    bridge = FileSignalBridge(signal_file)
    payload = bridge.fetch_signal()
    assert payload.symbol == "BTC-USDT"


def test_file_bridge_handles_missing_file(tmp_path: Path):
    signal_file = tmp_path / "nonexistent.json"
    bridge = FileSignalBridge(signal_file)
    payload = bridge.fetch_signal()
    assert payload is None


def test_file_bridge_handles_malformed_json(tmp_path: Path):
    signal_file = tmp_path / "bad.json"
    signal_file.write_text("not valid json")

    bridge = FileSignalBridge(signal_file)
    payload = bridge.fetch_signal()
    assert payload is None
