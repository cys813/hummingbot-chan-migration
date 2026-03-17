# Hummingbot Native Engine Integration Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the next integration phase that attaches the migrated Chan signal pipeline to Hummingbot’s native strategy/backtest engine interfaces instead of relying on the current lightweight replay glue layer, so that Hummingbot becomes the primary simulation/execution host.

**Architecture:** Keep the migrated Chan logic (`chan_core + chan_adapter`) as the custom signal-generation layer, but shift hosting responsibilities from repo-local replay glue toward actual Hummingbot-native engine abstractions. The integration should preserve the current clean separation between analysis and execution while replacing custom backtest scaffolding with Hummingbot-native strategy and simulation entrypoints wherever feasible.

**Tech Stack:** Python, Hummingbot-native strategy/backtest interfaces, custom signal wrappers, adapter-to-host integration, pytest, host-level integration tests

---

## 1. Why This Phase Exists

The project has already established:
- migrated Chan analytical core,
- converged signal policy,
- parity alignment on tested windows,
- Hummingbot-facing wrapper and backtest adapter,
- an end-to-end lightweight replay flow.

However, the current backtest integration is still only **Hummingbot-style**, not truly **Hummingbot-native**.

The remaining gap is that:
- the replay loop is still repo-local,
- order simulation and accounting are not yet delegated to Hummingbot-native host structures,
- performance reporting is still local/lightweight,
- and the current wrapper is not yet attached to real Hummingbot strategy/backtest classes.

This phase exists to close that host-integration gap.

---

## 2. Primary Architectural Intent

### Keep custom logic limited to:
- Chan analysis
- Chan signal policy
- translation of signal intent into a host-consumable form

### Hand off to Hummingbot:
- native backtest loop
- order simulation model
- position/accounting model
- backtest result generation
- host lifecycle semantics

This is the explicit target state.

---

## 3. High-Level Integration Target

The target architecture should look like this:

```text
chan_core + chan_adapter
        ↓
Hummingbot-native strategy wrapper
        ↓
Hummingbot-native backtest/simulation engine
        ↓
native order/portfolio/performance outputs
```

The custom repo should stop short of re-implementing the host once this layer works.

---

## 4. Core Design Questions

This phase must answer four practical questions.

### 4.1 What exact Hummingbot-native abstraction should host the Chan signal logic?
Possible candidates:
- a native strategy class
- a controller/executor style wrapper
- a minimal signal-driven adapter strategy

### 4.2 What parts of the current `hb_integration` glue remain useful?
Some current files may survive as transitional glue; others should disappear or become thin shims.

### 4.3 How should directional signal intent be expressed to Hummingbot?
- direct buy/sell action intent?
- target position semantics?
- strategy callback return semantics?

### 4.4 How can integration remain testable without requiring live deployment?
The first milestone must still be paper/backtest only.

---

## 5. Integration Model Recommendation

### Recommended first model
Use a **native strategy wrapper** that:
- receives Hummingbot-native market/backtest inputs,
- converts them into the dataframe/window shape expected by `ChanSignalProvider`,
- returns or triggers Hummingbot-native directional behavior.

This is effectively an evolution of the current `signal_strategy.py`, but implemented against real host abstractions instead of a standalone wrapper shell.

### Why this is preferred
- keeps custom signal logic isolated,
- keeps integration reasoning straightforward,
- minimizes long-term maintenance burden,
- avoids forcing target-position abstraction too early.

### Alternative model for later
If Hummingbot-native architecture strongly prefers target-position semantics, a second-stage adapter can be introduced later.
But the first milestone should stay as direct and traceable as possible.

---

## 6. Proposed Module Evolution

### Existing modules likely to evolve
- `src/hummingbot_chan/hb_integration/signal_strategy.py`
- `src/hummingbot_chan/hb_integration/backtest_adapter.py`

### New modules likely needed
- `src/hummingbot_chan/hb_integration/native_strategy.py`
- `src/hummingbot_chan/hb_integration/native_bridge.py`
- `tests/hb_integration/test_native_strategy.py`
- `tests/hb_integration/test_native_engine_flow.py`

### Intended roles

#### `native_strategy.py`
Implements or wraps the Hummingbot-native strategy-facing interface.

#### `native_bridge.py`
Adapts host input/output semantics between Hummingbot-native objects and the repo’s signal layer.

#### Existing `signal_strategy.py`
May remain as a lightweight intermediate abstraction or become a pure helper.

#### Existing `backtest_adapter.py`
May remain as a replay-fixture helper for tests, but should stop pretending to be the long-term host path.

---

## 7. What Should Be Delegated Immediately

### 7.1 Order simulation semantics
Once native integration begins, repo-local replay logic should not be the place where order/fill semantics are authored.

### 7.2 Position and accounting state
Portfolio and position evolution should migrate toward Hummingbot-native modeling.

### 7.3 Performance summary
Backtest result interpretation should begin to come from Hummingbot-native outputs instead of custom lightweight summaries alone.

### 7.4 Host lifecycle
The integration should stop inventing its own host loop once the native engine path is available.

---

## 8. Transitional Components That Can Remain Temporarily

Not everything should be removed immediately.
The following may remain as transitional/testing utilities:

- `hb_integration/backtest_adapter.py` as a deterministic fixture harness
- local result summaries for debugging
- existing replay-flow tests as smoke harnesses

These remain useful, but they should no longer define the desired end-state architecture.

---

## 9. First Native Integration Milestone

The first milestone should be intentionally narrow.

### Proposed target
- one symbol (`BTC-USDT`)
- one timeframe (`1h`)
- one Hummingbot-native strategy wrapper
- one backtest run through Hummingbot-native host interfaces
- no live exchange
- no multi-symbol support

### What this milestone must prove
- Chan signal generation can be called from inside the native host path
- Hummingbot-native simulation loop accepts and processes the strategy wrapper
- result artifacts are produced through host-native mechanisms

That is enough for phase 1 of native integration.

---

## 10. Validation Strategy

### Validation layer 1 — Native wrapper correctness
Can the wrapper accept host inputs and call the migrated signal provider correctly?

### Validation layer 2 — Native engine integration flow
Can a full single-symbol backtest run through the Hummingbot-native path?

### Validation layer 3 — Behavioral sanity
Do native host outputs broadly align with expectations from the parity-aligned Chan signal logic?

### Validation layer 4 — Delegation success
Is the repo now relying less on custom backtest logic and more on Hummingbot-native structures?

---

## 11. Risks and Mitigations

### Risk 1: Hummingbot-native API fit is more awkward than expected
**Mitigation:** preserve current `hb_integration` glue as fallback while exploring native strategy interface.

### Risk 2: Too much translation logic leaks into strategy wrapper
**Mitigation:** keep `chan_adapter` as the signal layer and isolate host semantics in `native_bridge.py`.

### Risk 3: Existing custom replay logic remains the de facto host forever
**Mitigation:** define success in terms of actual native engine usage, not “host-like” tests.

### Risk 4: Native engine integration changes signal semantics indirectly
**Mitigation:** continue using parity-aligned signal tests and minimal-scope backtest fixtures.

---

## 12. Suggested File Additions / Modifications

### New files
- `src/hummingbot_chan/hb_integration/native_strategy.py`
- `src/hummingbot_chan/hb_integration/native_bridge.py`
- `tests/hb_integration/test_native_strategy.py`
- `tests/hb_integration/test_native_engine_flow.py`

### Likely modified files
- `src/hummingbot_chan/hb_integration/signal_strategy.py`
- `src/hummingbot_chan/hb_integration/backtest_adapter.py`
- `README.md`

---

## 13. Acceptance Criteria

This design is successful when implementation can achieve the following:
- the migrated Chan signal pipeline is callable from a Hummingbot-native strategy wrapper,
- a single-symbol native host backtest path can run end-to-end,
- host responsibilities (simulation/accounting/reporting) are increasingly delegated to Hummingbot-native structures,
- repo-local replay logic becomes secondary rather than primary,
- the integration remains testable and does not require live deployment.

---

## 14. Recommendation

Proceed with a narrow native-integration milestone focused on one strategy wrapper and one end-to-end single-symbol backtest.

The immediate goal is not generality.
The immediate goal is to prove that the project can cross the boundary from “Hummingbot-style” to “Hummingbot-native.”
