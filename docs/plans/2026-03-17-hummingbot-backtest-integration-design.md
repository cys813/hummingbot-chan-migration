# Hummingbot Backtest Integration Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the integration path for running the migrated Chan strategy logic inside Hummingbot’s own backtest/simulation framework so that signal generation remains custom while market replay, order simulation, position evolution, and performance measurement are delegated to Hummingbot as much as possible.

**Architecture:** Treat the current `chan_core + chan_adapter` stack as the custom alpha/signal layer and treat Hummingbot as the execution and backtest host. The integration design should minimize custom execution/runtime duplication, reuse Hummingbot’s existing simulation flow wherever practical, and place only the signal-generation responsibilities inside custom modules.

**Tech Stack:** Python, Hummingbot strategy/backtest primitives, custom signal adapter modules, replay/backtest integration, minimal glue code

---

## 1. Why This Is the Right Direction Now

The project has already invested significantly in:
- Chan core extraction,
- incremental structural analysis,
- signal policy convergence,
- parity validation against the original system,
- execution-host and lifecycle scaffolding.

However, the user has now made the desired architectural direction explicit:
- reuse Hummingbot’s own backtest/simulation framework as much as possible,
- keep custom logic focused on signal generation,
- avoid carrying a redundant custom backtest/execution stack long term.

This means the next step is not more standalone execution scaffolding.
It is **host integration**.

---

## 2. High-Level Design Principle

### Custom logic should answer:
- What is the Chan signal right now?
- Possibly: what directional intent or target should be expressed?

### Hummingbot should answer:
- How the market replay runs
- How orders are simulated
- How positions evolve
- How PnL and performance are measured
- How paper/simulation lifecycle is managed

The integration should preserve this boundary.

---

## 3. What Should Remain Custom

### 3.1 Chan core analysis
Custom and retained inside this repo:
- `chan_core/models.py`
- `chan_core/analyzer.py`
- `chan_core/incremental.py`

### 3.2 Signal policy
Also custom:
- `chan_adapter/signal_provider.py`
- related policy logic that decides LONG/SHORT/HOLD from structural analysis

### 3.3 Minimal Hummingbot glue
Potentially custom:
- wrapper/adapter that converts Chan signal output into the interface expected by Hummingbot backtest components

---

## 4. What Should Be Delegated to Hummingbot

### 4.1 Market replay / backtest loop
Hummingbot should own the bar/tick progression logic if possible.

### 4.2 Simulated order placement and fill logic
Avoid preserving or expanding a parallel custom simulation stack unless strictly necessary for unsupported cases.

### 4.3 Position accounting / portfolio evolution
Prefer Hummingbot-native accounting semantics.

### 4.4 Performance reporting
Prefer Hummingbot-generated backtest outputs/metrics over inventing a second measurement stack.

---

## 5. Core Integration Question

The central design question is:

> What is the cleanest interface between the custom Chan signal layer and Hummingbot’s backtest host?

There are three plausible models.

---

## 6. Integration Model Options

## Option A — Directional Signal Wrapper Strategy

Create a Hummingbot-compatible strategy wrapper that:
- obtains current market bars,
- calls `ChanSignalProvider`,
- translates `LONG` / `SHORT` / `HOLD` into Hummingbot-native strategy actions.

### Pros
- simplest conceptual mapping
- makes custom logic clearly upstream
- easy to reason about

### Cons
- may require careful handling of repeated signals and position transitions
- depends on how naturally Hummingbot accepts directional strategy actions in backtests

### Suitability
**Strong candidate for the first integration pass.**

---

## Option B — Target Position Adapter

Instead of producing directional labels only, adapt Chan outputs into a target-position semantic that Hummingbot backtest machinery can consume.

For example:
- `LONG` -> target long exposure
- `SHORT` -> target short exposure
- `HOLD` -> keep current target or flat depending on policy

### Pros
- often maps better to execution/backtest hosts
- can reduce signal repetition ambiguity

### Cons
- introduces another interpretation layer
- risks distancing the integration from original signal semantics if not carefully defined

### Suitability
Good second-stage refinement if directional wrapper proves awkward.

---

## Option C — Preserve Current Custom Execution Host and Use Hummingbot Only Partially

Use Hummingbot only for selected backtest pieces while keeping significant custom controller/execution logic active.

### Pros
- minimal rewrite of existing custom host work

### Cons
- preserves two partially overlapping execution models
- undermines the user’s preference to reuse Hummingbot as much as possible

### Suitability
Least preferred except where Hummingbot host APIs cannot cleanly express required behavior.

---

## Recommendation

Start with **Option A: Directional Signal Wrapper Strategy**.

This keeps the architecture clear:
- Chan code generates signal intent,
- Hummingbot hosts simulation/backtest behavior.

If needed later, evolve toward target-position semantics.

---

## 7. Proposed New Integration Layer

### Suggested files
- `src/hummingbot_chan/hb_integration/signal_strategy.py`
- `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- `tests/hb_integration/test_signal_strategy.py`
- `tests/hb_integration/test_backtest_adapter.py`

### Responsibilities

#### `signal_strategy.py`
- wrap Chan signal provider in a Hummingbot-facing strategy abstraction
- map current market input to signal decisions
- expose actions in the form Hummingbot expects

#### `backtest_adapter.py`
- handle any glue needed between repo-local fixtures/dataframes and Hummingbot backtest entrypoints
- keep Hummingbot-specific wiring out of core signal modules

---

## 8. Data Flow Design

### Proposed flow
1. Hummingbot backtest/replay host provides current market state / bars
2. integration wrapper converts market state to the dataframe/input shape needed by `ChanSignalProvider`
3. `ChanSignalProvider` outputs directional signal intent
4. integration wrapper translates signal intent into Hummingbot strategy/backtest actions
5. Hummingbot handles simulation, positions, PnL, and performance metrics

This keeps the signal layer pure and the host layer responsible for execution semantics.

---

## 9. Design Implications for Existing Custom Modules

### 9.1 `chan_core` stays
No change — this remains the migrated analytical engine.

### 9.2 `chan_adapter` stays
This remains the local signal-generation policy layer.

### 9.3 Current custom execution/lifecycle scaffolding becomes transitional
Modules built for internal lifecycle experimentation remain useful as reference and fallback, but should no longer be treated as the primary long-term backtest host if Hummingbot-native integration succeeds.

### 9.4 Avoid deleting transitional layers too early
Do not remove them yet. They may still be useful for:
- debugging,
- parity checks,
- fallback behavior,
- or unsupported host edge cases.

But their role should become secondary.

---

## 10. What the First Integration Should Prove

The first Hummingbot backtest integration milestone does **not** need to prove everything.
It should prove at least this:

- the migrated Chan signal provider can drive a Hummingbot-compatible strategy wrapper,
- a backtest can run end-to-end on one symbol/timeframe,
- Hummingbot handles replay/performance accounting,
- the repo is no longer dependent on its own custom execution path for basic simulation.

That is already a major milestone.

---

## 11. Suggested Initial Scope

### Symbol/timeframe
- `BTC-USDT`
- `1h`

### Mode
- backtest/simulated only

### Data source
- start with deterministic local fixture data already used elsewhere in the project

### Strategy behavior
- directional signal to action translation only
- no advanced multi-symbol or portfolio logic in first pass

---

## 12. Validation Strategy

### Validation layer 1 — Integration harness correctness
Ensure the wrapper can call the migrated signal provider and produce valid Hummingbot-consumable outputs.

### Validation layer 2 — End-to-end backtest runs
Ensure a single backtest completes without relying on the older custom host.

### Validation layer 3 — Behavioral sanity
Check that emitted actions make sense relative to known parity fixture windows.

### Validation layer 4 — Comparative confidence
If practical, compare coarse backtest behavior against expectations from the original system, but do not require perfect metric parity in the first pass.

---

## 13. Acceptance Criteria

This design is successful when implementation can achieve all of the following:
- custom Chan signal generation remains isolated in `chan_core + chan_adapter`,
- Hummingbot backtest host is actually used for simulation/performance flow,
- integration glue remains minimal and explicit,
- the first single-symbol backtest can run end-to-end,
- the project no longer depends on custom runtime drill logic as the primary validation path for basic simulation.

---

## 14. Recommendation

Proceed with a **minimal Hummingbot-facing directional signal wrapper** as the first integration step.

Do not over-generalize yet.
The immediate objective is to prove that:
- the migrated Chan signal pipeline can drive Hummingbot backtest flow,
- and that Hummingbot can take over as the main simulation host.
