# Paper Runtime Drill Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design a paper/simulated runtime drill for `/home/cys/projects/hummingbot-chan-migration` that exercises the now-integrated Chan core, converged signal policy, controller gating, execution lifecycle, and runtime state transitions under realistic bar-by-bar replay conditions before any live deployment attempt.

**Architecture:** Use the existing migration repo as a self-contained execution host with internal Chan signal generation. Feed it deterministic replayed OHLCV input, run through the current strategy/controller/execution stack, and observe runtime behavior across multiple bars. The goal is not only test correctness, but operational confidence in how the system behaves over a sequence of decisions and state transitions.

**Tech Stack:** Python, pytest, replay fixtures, simulated/paper lifecycle components, state transition inspection, bar-by-bar runtime drill harness

---

## 1. Why a Runtime Drill Is the Right Next Step

The project has already completed several major milestones:
- Chan core fork integration
- signal policy convergence
- parity alignment on selected windows
- execution-host architecture
- simulated and paper-mode connector scaffolding

At this point, the biggest remaining uncertainty is not static correctness.
It is **runtime behavior over time**.

A runtime drill is needed to answer questions like:
- does signal generation stay stable bar-to-bar,
- does pending confirmation block behavior work in practice,
- do state transitions remain coherent across a replay sequence,
- does the integrated execution host behave sensibly when signals appear, disappear, or repeat?

---

## 2. Runtime Drill Goals

### Primary goals
- Validate the integrated system in a replay-driven runtime flow
- Exercise the migrated Chan core in a more operational context than isolated tests
- Observe controller decisions across multiple bars
- Confirm state transitions under close-only / pending-confirmation logic
- Verify that runtime state remains coherent and inspectable
- Build confidence before trying more realistic paper/live connector exercises

### Non-goals
- No live trading
n- No exchange network dependency
- No portfolio-level or multi-symbol orchestration in this phase
- No full production daemonization

---

## 3. Recommended Drill Scope

### Initial drill scope
- single symbol
- single timeframe
- deterministic OHLCV replay
- simulated or paper-safe execution path only

### Recommended first symbol/timeframe
Start with:
- `BTC-USDT`
- `1h`

Reason:
- already used in parity work
- likely most understandable to interpret
- enough history available from original project fixtures

---

## 4. What the Drill Should Exercise

## 4.1 Chan signal generation under replay
For each new bar:
- update the replay window
- run the migrated Chan signal provider
- record produced signal or no-signal
- record why signal fired or did not fire

## 4.2 Controller decision sequence
For each replay step:
- build decision context
- apply controller gates
- observe action resolution
- record guard/risk reasons when no action occurs

## 4.3 Execution lifecycle
When a signal leads to action:
- submit through simulated/paper-safe execution path
- record in-flight state
- update confirmation state
- replay follow-on bars and observe state transitions

## 4.4 Runtime state observability
The drill should capture structured runtime facts such as:
- latest signal
- current action
- position state
- order state
- pending confirmation flags
- no-action reason

This is where a runtime drill provides value beyond unit and parity tests.

---

## 5. Recommended Drill Harness Design

### Suggested new layer
Create a dedicated drill harness rather than overloading existing production-like entrypoints.

### Suggested files
- `src/hummingbot_chan/drill/replay_runner.py`
- `src/hummingbot_chan/drill/result.py`
- `tests/drill/test_replay_runner.py`
- `tests/drill/test_runtime_sequence.py`

### Responsibilities of the drill runner
- load replay dataframe fixture
- step through bars sequentially
- build market-data input for each step
- call migrated signal provider / controller
- collect step-by-step runtime outputs
- expose a summary for assertions and debugging

---

## 6. Suggested Replay Output Model

A runtime drill should produce structured results, not just prints.

### Example result per step
- bar index
- timestamp (if available)
- signal output
- action output
- guard/risk reason
- position side
- awaiting confirmation
- execution result summary

### Example drill summary
- total signals emitted
- total actions submitted
- total holds/no-actions
- number of pending-confirmation blocks
- number of completed close-only flows

This will make future diagnostics much easier.

---

## 7. Critical Runtime Behaviors To Validate

## 7.1 Signal stability
The drill should help answer:
- does the signal flip noisily bar-to-bar,
- does the system emit repeated identical actions unnecessarily,
- is the recent-bar window behavior sensible?

## 7.2 Close-only behavior over time
When the signal reverses:
- does the system close current direction,
- block new direction while confirmation is pending,
- then permit new direction only after confirmation?

## 7.3 No-action reasons are explainable
The drill should make it clear whether no-action came from:
- no signal,
- stale or invalid state,
- guard block,
- pending confirmation,
- risk block.

## 7.4 Runtime state does not drift incoherently
Over many replay steps, runtime fields should not end up in contradictory states.

---

## 8. Suggested Drill Scenarios

### Scenario A — Mostly hold behavior
Use a window where the system should mostly remain inactive.
This validates stable inactivity.

### Scenario B — Long signal emergence
Use a window where the system should eventually produce a long-side action.

### Scenario C — Short signal emergence
Use a window where the system should produce a short-side action.

### Scenario D — Reverse close-only sequence
Use a window that triggers a direction reversal and validates pending-confirmation behavior over multiple steps.

### Scenario E — Repeated same-direction persistence
Use a window where signal remains aligned across multiple bars and ensure the system does not spam duplicate actions.

---

## 9. Suggested File Additions / Modifications

### New files
- `src/hummingbot_chan/drill/replay_runner.py`
- `src/hummingbot_chan/drill/result.py`
- `tests/drill/test_replay_runner.py`
- `tests/drill/test_runtime_sequence.py`

### Potentially modified files
- `src/hummingbot_chan/strategy/controller.py`
- `src/hummingbot_chan/strategy/result.py`
- `src/hummingbot_chan/chan_adapter/signal_provider.py`
- `README.md`

If modifications are needed, they should be to expose structured results more cleanly, not to redesign the core architecture.

---

## 10. Validation Strategy

### Validation level 1 — Drill harness correctness
Ensure the runner steps deterministically through bars and captures outputs.

### Validation level 2 — Scenario assertions
Ensure specific scenarios show expected signal/action/pending behavior.

### Validation level 3 — Human-readable inspection
Drill output should be easy to inspect manually when needed.

The drill is both a test harness and a diagnostic lens.

---

## 11. Acceptance Criteria

The paper runtime drill design is successful when implementation can:
- replay deterministic OHLCV windows bar-by-bar,
- run the integrated Chan signal path inside the migration repo,
- capture controller and execution-host decisions over time,
- show close-only and pending-confirmation behavior in sequence,
- produce structured results suitable for both assertions and inspection,
- increase operational confidence without requiring live deployment.

---

## 12. Recommendation

Implement the runtime drill before attempting deeper paper/live operational integration.

This is the lowest-risk way to expose runtime sequencing problems that do not show up in unit tests, parity tests, or one-step integrations.
