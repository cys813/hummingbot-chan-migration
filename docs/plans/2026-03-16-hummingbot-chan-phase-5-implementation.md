# Hummingbot Chan Phase 5 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement the phase-5 Chan signal bridge so the migration repository can ingest validated Chan-derived signals from the original quant system through a file-based bridge while preserving execution-host safety, controller gating, and reverse-signal close-only behavior.

**Architecture:** Add a versioned signal contract, validation layer, file-based external bridge, ingestion state tracking, and controller integration for externally sourced signals. Keep the original quant system as the signal producer and this repository as the execution consumer.

**Tech Stack:** Python, pytest, dataclasses/enums, JSON file bridge, schema/contract validation, controller integration

---

### Task 1: Add Chan signal contract models

**Files:**
- Create: `src/hummingbot_chan/signal_engine/contract.py`
- Test: `tests/signal_engine/test_contract.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.signal_engine.contract import ChanSignalContract


def test_chan_signal_contract_requires_version_and_symbol():
    payload = ChanSignalContract(version="1", signal_id="abc", symbol="BTC-USDT", signal="LONG", timestamp=1, source="chan")
    assert payload.version == "1"
    assert payload.symbol == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_contract.py -q`
Expected: FAIL because contract file does not exist yet

**Step 3: Write minimal implementation**

Create normalized contract dataclass/model with required fields:
- `version`
- `signal_id`
- `symbol`
- `signal`
- `timestamp`
- `source`
- optional `reason`
- optional `confidence`

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_contract.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/contract.py tests/signal_engine/test_contract.py
git commit -m "feat: add chan signal contract model"
```

---

### Task 2: Add signal validator

**Files:**
- Create: `src/hummingbot_chan/signal_engine/validator.py`
- Test: `tests/signal_engine/test_validator.py`

**Step 1: Write the failing test**

```python
from hummingbot_chan.signal_engine.contract import ChanSignalContract
from hummingbot_chan.signal_engine.validator import SignalValidator


def test_validator_accepts_fresh_matching_signal():
    payload = ChanSignalContract(version="1", signal_id="abc", symbol="BTC-USDT", signal="LONG", timestamp=9999999999, source="chan")
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is True
    assert reason is None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_validator.py -q`
Expected: FAIL because validator does not exist yet

**Step 3: Write minimal implementation**

Implement validation for:
- required supported signal values
- symbol match
- version support
- timestamp freshness

Return `(valid, reason)` or equivalent structured result.

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_validator.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/validator.py tests/signal_engine/test_validator.py
git commit -m "feat: add chan signal validator"
```

---

### Task 3: Add bridge abstraction and file bridge implementation

**Files:**
- Create: `src/hummingbot_chan/signal_engine/bridge.py`
- Create: `src/hummingbot_chan/signal_engine/file_bridge.py`
- Test: `tests/signal_engine/test_file_bridge.py`

**Step 1: Write the failing test**

```python
import json
from pathlib import Path
from hummingbot_chan.signal_engine.file_bridge import FileSignalBridge


def test_file_bridge_reads_json_signal(tmp_path: Path):
    signal_file = tmp_path / "signal.json"
    signal_file.write_text(json.dumps({
        "version": "1",
        "signal_id": "abc",
        "symbol": "BTC-USDT",
        "signal": "LONG",
        "timestamp": 9999999999,
        "source": "chan"
    }))

    bridge = FileSignalBridge(signal_file)
    payload = bridge.fetch_signal()
    assert payload.symbol == "BTC-USDT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_file_bridge.py -q`
Expected: FAIL because bridge files do not exist yet

**Step 3: Write minimal implementation**

Add:
- bridge abstraction
- file bridge that reads JSON and maps into contract model
- safe behavior on missing file / malformed JSON

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_file_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/bridge.py src/hummingbot_chan/signal_engine/file_bridge.py tests/signal_engine/test_file_bridge.py
git commit -m "feat: add file-based chan signal bridge"
```

---

### Task 4: Extend runtime state for signal ingestion visibility

**Files:**
- Modify: `src/hummingbot_chan/state/models.py`
- Test: `tests/state/test_models.py`

**Step 1: Write the failing test**

Add tests for fields such as:
- `last_signal_id`
- `last_signal_timestamp`
- `last_signal_source`
- `last_signal_validation_error`
- `signal_stale`

**Step 2: Run test to verify it fails**

Run: `pytest tests/state/test_models.py -q`
Expected: FAIL on missing fields

**Step 3: Write minimal implementation**

Extend runtime state with signal-ingestion tracking fields.

**Step 4: Run test to verify it passes**

Run: `pytest tests/state/test_models.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/state/models.py tests/state/test_models.py
git commit -m "feat: add signal ingestion runtime fields"
```

---

### Task 5: Add external signal provider / ingestion integration

**Files:**
- Modify: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Modify: `src/hummingbot_chan/strategy/controller.py`
- Modify: `src/hummingbot_chan/strategy/result.py`
- Test: `tests/strategy/test_chan_perp_strategy.py`

**Step 1: Write the failing test**

Add a strategy/controller test showing:
- external bridge supplies valid signal,
- validated signal reaches controller,
- result reflects externally sourced signal path.

**Step 2: Run test to verify it fails**

Run: `pytest tests/strategy/test_chan_perp_strategy.py -q`
Expected: FAIL before external bridge path is integrated

**Step 3: Write minimal implementation**

Update strategy/controller flow so it can:
- fetch external signal through bridge,
- validate it,
- update runtime state,
- block safely on invalid/stale signals,
- continue using existing decision/execution path for valid signals.

**Step 4: Run test to verify it passes**

Run: `pytest tests/strategy/test_chan_perp_strategy.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/strategy/chan_perp_strategy.py src/hummingbot_chan/strategy/controller.py src/hummingbot_chan/strategy/result.py tests/strategy/test_chan_perp_strategy.py
git commit -m "feat: integrate external chan signal ingestion"
```

---

### Task 6: Add validator rejection coverage for stale/invalid/mismatched signals

**Files:**
- Modify: `tests/signal_engine/test_validator.py`

**Step 1: Write the failing test**

Add tests covering:
- stale timestamp rejected
- wrong symbol rejected
- unsupported version rejected
- unsupported signal value rejected

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_validator.py -q`
Expected: FAIL until validator handles all cases

**Step 3: Write minimal implementation**

Expand validator as needed to make all rejection cases explicit.

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_validator.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/validator.py tests/signal_engine/test_validator.py
git commit -m "test: add stale and invalid chan signal validation coverage"
```

---

### Task 7: Add safe missing-file and malformed-file bridge behavior

**Files:**
- Modify: `tests/signal_engine/test_file_bridge.py`

**Step 1: Write the failing test**

Add tests covering:
- missing signal file -> safe no payload / handled error
- malformed JSON -> safe failure path

**Step 2: Run test to verify it fails**

Run: `pytest tests/signal_engine/test_file_bridge.py -q`
Expected: FAIL until bridge handles error paths safely

**Step 3: Write minimal implementation**

Update file bridge to fail safely and predictably for missing or malformed files.

**Step 4: Run test to verify it passes**

Run: `pytest tests/signal_engine/test_file_bridge.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/hummingbot_chan/signal_engine/file_bridge.py tests/signal_engine/test_file_bridge.py
git commit -m "feat: add safe file-bridge failure handling"
```

---

### Task 8: Add integration test for external valid signal flow

**Files:**
- Create: `tests/integration/test_external_signal_flow.py`

**Step 1: Write the failing test**

Add integration flow:
1. file bridge reads valid external signal
2. validator accepts it
3. controller produces expected action
4. execution host remains in charge of close-only semantics

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_external_signal_flow.py -q`
Expected: FAIL until external signal path is wired end-to-end

**Step 3: Write minimal implementation**

Use file bridge + validator + current controller path to make the flow pass.

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_external_signal_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_external_signal_flow.py
git commit -m "test: add external chan signal integration flow"
```

---

### Task 9: Add integration test for stale/invalid external signal no-action behavior

**Files:**
- Modify: `tests/integration/test_external_signal_flow.py`

**Step 1: Write the failing test**

Add integration cases showing:
- stale signal -> no-action
- invalid symbol -> no-action
- malformed bridge input -> no-action / safe error state

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_external_signal_flow.py -q`
Expected: FAIL until safety path is fully integrated

**Step 3: Write minimal implementation**

Ensure runtime state and result model expose why the signal was rejected.

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_external_signal_flow.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/integration/test_external_signal_flow.py src/hummingbot_chan/strategy/result.py src/hummingbot_chan/strategy/controller.py
git commit -m "test: add safe no-action behavior for stale or invalid external signals"
```

---

### Task 10: Update README and run full verification

**Files:**
- Modify: `README.md`

**Step 1: Update README**

Document:
- signal contract
- file bridge path
- validator responsibilities
- current migration boundary between original quant system and execution host
- why stale/invalid signals fail safe

**Step 2: Run full verification**

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for chan signal bridge"
```

---

## Final Verification Checklist

Before claiming phase 5 is complete, verify with fresh evidence that:
- Chan signal contract exists and is versioned,
- validator rejects stale/invalid/mismatched signals,
- file bridge safely reads valid JSON and safely handles missing/malformed input,
- strategy/controller can consume validated external signals,
- reverse close-only safety remains under externally sourced signals,
- full test suite passes from repo root.

Run:

```bash
cd /home/cys/projects/hummingbot-chan-migration && pytest -q
```

Expected: full suite passes with zero failures
