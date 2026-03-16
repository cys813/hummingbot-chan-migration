# Hummingbot Chan Phase 5 Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the phase-5 Chan adapter / signal bridge architecture so the migration repository can begin consuming real Chan-derived signals from the original quant system without collapsing the separation between research logic and execution host logic.

**Architecture:** Preserve the migration repository as an execution host and keep the original quant project as the source of truth for Chan computation. Phase 5 introduces a clear signal contract, an external bridge/adaptation layer, ingestion and validation logic inside the Hummingbot migration repo, and failure-safe policies for stale, missing, or incompatible signals.

**Tech Stack:** Python, pytest, dataclasses/enums, local bridge interfaces, contract validation, adapter/bridge modules, file/API/IPC abstraction-ready interfaces

---

## 1. Why Phase 5 Exists

Phases 1 through 4 built the execution host side:
- strategy skeleton,
- action semantics,
- sync and event-aware architecture,
- simulated lifecycle validation,
- paper/live connector binding skeleton.

What is still missing is the actual migration seam for your proprietary Chan logic.

Phase 5 exists to solve that seam cleanly.

The original quant system should remain:
- independently evolvable,
- the source of truth for Chan computation,
- free from Hummingbot execution concerns.

The migration repo should remain:
- the execution host,
- responsible for ingestion, validation, gating, and order handling,
- free from embedded Chan research internals.

---

## 2. Phase 5 Goals

### Primary goals
- Define a stable Chan signal contract
- Add a signal bridge boundary between the original quant system and this migration repo
- Support at least one local bridge path for early integration
- Validate freshness and compatibility of inbound Chan signals
- Keep execution host logic independent from Chan algorithm internals
- Preserve reverse-signal close-only safety even when signals come from an external source

### Non-goals
- No full migration of Chan computational code into this repo
- No multi-symbol orchestration yet
- No full distributed messaging bus yet
- No replacement of the original quant system as the research host

---

## 3. Design Principles

### 3.1 Research and execution remain separate systems
The original quant project computes Chan structure and signals.
This migration repo consumes a normalized signal product.

### 3.2 Signal contract first, transport second
Before choosing file/API/IPC details, define what a valid inbound Chan signal means.

### 3.3 Stale or invalid signals must fail safe
If the bridge delivers stale, malformed, or incompatible signals, the execution host must prefer no-action over risky behavior.

### 3.4 No hidden coupling
The migration repo should not depend on internal data structures from the original quant project. Communication should happen through an explicit contract.

---

## 4. Core Phase 5 Components

## 4.1 Chan Signal Contract

Define the minimum normalized payload that the execution host can trust.

### Recommended fields
- `symbol`
- `timestamp`
- `signal`
- `confidence` (optional)
- `reason`
- `source`
- `timeframe` or `context_window` (optional but useful)
- `signal_id` (recommended for deduplication)
- `version` (required for contract evolution)

### Signal values
At minimum:
- `LONG`
- `SHORT`
- `FLAT`
- `HOLD`

### Suggested file
- `src/hummingbot_chan/signal_engine/contract.py`

---

## 4.2 External Signal Bridge Interface

The execution host needs an abstraction for obtaining external Chan-derived signals.

### Responsibilities
- fetch or receive latest signal payload,
- validate contract version and required fields,
- expose freshness information,
- return normalized internal signal model.

### Suggested file
- `src/hummingbot_chan/signal_engine/bridge.py`

### Important rule
This interface should not know Chan internals; it should only understand the normalized signal contract.

---

## 4.3 Bridge Transport Adapters

The architecture should be transport-ready without overcommitting too early.

### Candidate bridge transports
1. **File-based bridge** (recommended first)
   - original quant system writes normalized signal JSON to a known path
   - migration repo reads and validates it

2. **Local API bridge**
   - migration repo queries a local service endpoint

3. **Python adapter bridge**
   - direct import/in-process bridge (least isolated, less preferred initially)

### Recommendation
Start with **file-based bridge** for phase 5 first implementation. It is:
- simple,
- inspectable,
- easy to test,
- low coupling.

### Suggested files
- `src/hummingbot_chan/signal_engine/file_bridge.py`
- later: `api_bridge.py` if needed

---

## 4.4 Signal Validation Layer

External signals should pass through validation before they reach controller logic.

### Validation concerns
- schema version matches expected contract
- required fields exist
- signal type is supported
- symbol matches configured runtime symbol
- timestamp freshness is within allowed threshold
- signal id is not duplicated if dedupe is enabled

### Suggested file
- `src/hummingbot_chan/signal_engine/validator.py`

### Failure behavior
On validation failure:
- log/record the reason,
- update runtime state,
- emit no-action rather than executing uncertain trades.

---

## 4.5 Signal Ingestion State

The execution host should track signal ingestion status explicitly.

### Recommended runtime/state fields
- `last_signal_id`
- `last_signal_timestamp`
- `last_signal_source`
- `last_signal_validation_error`
- `signal_stale`

### Why this matters
This will be essential for debugging integration between the quant system and execution host.

---

## 5. Recommended First Bridge Mode: File-Based

Phase 5 should likely begin with a file bridge.

### Expected flow
1. Original quant system computes Chan signal
2. It writes a normalized JSON payload to a configured file path
3. Migration repo bridge reads payload
4. Validator checks version, symbol, freshness, schema
5. Signal provider converts payload into local internal signal object
6. Controller consumes it under existing gating rules

### Why this is a good first step
- easy to inspect manually
- easy to replay in tests
- does not require network service orchestration
- preserves system separation

### Trade-off
Not as real-time or scalable as API/queue methods, but perfect for initial migration boundary validation.

---

## 6. Controller / Runtime Implications

The controller should not care whether a signal came from a stub or external bridge, but runtime state should.

### Phase 5 controller requirements
- accept validated external signal state as input,
- block action if signal is stale or invalid,
- keep existing connector/pending-confirmation safety gates,
- preserve reverse-signal close-only semantics.

### Runtime visibility
The system should clearly surface whether no-action was caused by:
- no signal yet,
- stale signal,
- invalid signal contract,
- symbol mismatch,
- pending confirmation,
- connector health issue.

---

## 7. Failure Modes to Design For

### 7.1 Missing signal file / no bridge response
Should degrade to no-action, not fallback to stale last-known action blindly.

### 7.2 Stale signal timestamp
Should block execution and mark signal stale.

### 7.3 Symbol mismatch
Should reject signal and record validation error.

### 7.4 Contract version mismatch
Should reject signal and record unsupported version.

### 7.5 Duplicate signal replay
Should either dedupe or treat as no-op depending on policy.

---

## 8. Suggested File Additions / Modifications

### New files
- `src/hummingbot_chan/signal_engine/contract.py`
- `src/hummingbot_chan/signal_engine/bridge.py`
- `src/hummingbot_chan/signal_engine/file_bridge.py`
- `src/hummingbot_chan/signal_engine/validator.py`
- `tests/signal_engine/test_contract.py`
- `tests/signal_engine/test_validator.py`
- `tests/signal_engine/test_file_bridge.py`
- `tests/integration/test_external_signal_flow.py`

### Likely modified files
- `src/hummingbot_chan/state/models.py`
- `src/hummingbot_chan/strategy/controller.py`
- `src/hummingbot_chan/strategy/result.py`
- `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- `README.md`

---

## 9. Testing Strategy for Phase 5

### Required tests
1. **Contract tests**
   - required fields
   - supported signal values
   - version support

2. **Validator tests**
   - stale signal rejected
   - symbol mismatch rejected
   - malformed payload rejected
   - valid payload accepted

3. **File bridge tests**
   - reads normalized JSON from path
   - handles missing file safely
   - returns normalized signal payload

4. **Integration tests**
   - external valid signal reaches controller and yields expected action intent
   - stale/invalid signal leads to safe no-action
   - reverse close-only still works with externally sourced signals

### Deferred tests
- live API bridge
- queue/bus transport
- full cross-repo end-to-end with original quant system writing real payloads

---

## 10. Acceptance Criteria

Phase 5 design is satisfied when implementation can achieve all of the following:
- migration repo can ingest a normalized Chan-derived signal through an explicit bridge,
- signal contract is versioned and validated,
- stale or invalid signals degrade safely to no-action,
- execution host remains decoupled from Chan computation internals,
- reverse-signal close-only safety continues to hold with externally sourced signals,
- architecture remains ready for later file -> API/IPC bridge evolution without redesigning the signal contract.

---

## 11. Recommended Execution Order

### Step 1
Define signal contract and validator

### Step 2
Add bridge abstraction and file bridge implementation

### Step 3
Extend runtime state with signal-ingestion metadata

### Step 4
Update controller to gate on validated external signal freshness

### Step 5
Add integration tests for external valid/invalid/stale signal flows

### Step 6
Update README with bridge semantics and future transport evolution path

---

## 12. Recommendation

Phase 5 should start with a **file-based Chan signal bridge**. It is the safest and clearest first migration seam.

Once file-based bridging is stable, the next options become straightforward:
- phase 5B: local API bridge,
- or later: direct integration with the original quant system’s production signal emission path.
