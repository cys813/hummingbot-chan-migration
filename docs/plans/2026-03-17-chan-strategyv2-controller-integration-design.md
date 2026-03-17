# Chan StrategyV2 Controller Integration Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Design the integration of the migrated Chan strategy into Hummingbot’s native `strategy_v2` backtesting architecture by expressing the strategy as a controller-compatible component rather than relying on repo-local wrapper layers as the long-term primary host path.

**Architecture:** Keep the migrated `chan_core + chan_adapter` as the custom alpha/signal layer, but wrap it in a Hummingbot `strategy_v2` directional trading controller so that `BacktestingEngineBase` and related host-native simulation components can drive the strategy. This design should maximize reuse of Hummingbot-native backtesting and minimize long-term duplication of host/runtime logic.

**Tech Stack:** Python, Hummingbot `strategy_v2` controllers/backtesting engine, custom controller config, market data provider integration, processed-data feature generation

---

## 1. Why This Is the Right Native Integration Path

Source inspection of the local Hummingbot codebase revealed that the strongest native backtesting pathway is not a simple CLI command but the `strategy_v2` architecture, especially:
- `hummingbot/strategy_v2/backtesting/backtesting_engine_base.py`
- `ControllerBase`
- `ControllerConfigBase`
- directional trading controller patterns

This means the cleanest long-term native integration path is not:
- continuing to expand repo-local backtest wrappers,

but instead:
- adapting the migrated Chan signal logic into a `strategy_v2` controller-compatible object.

---

## 2. Core Design Principle

### Keep custom logic limited to signal generation
The migrated Chan modules should remain responsible for:
- structural analysis,
- signal policy,
- position-aware action intent.

### Let Hummingbot host backtesting and execution semantics
Hummingbot should increasingly own:
- market replay
- backtesting data feed initialization
- executor simulation
- position accounting
- performance summary

This is the strongest interpretation of the user’s preference to reuse Hummingbot as much as possible.

---

## 3. Native Host Expectations We Must Satisfy

`BacktestingEngineBase.run_backtesting()` expects a controller config and a controller class that can:
- be instantiated with a config and market data provider,
- call `update_processed_data()`,
- provide `processed_data["features"]` or equivalent runtime data,
- and ultimately emit executor actions.

This means the migration target is not a free-form wrapper.
It is a controller-shaped object.

---

## 4. Recommended Integration Shape

### New custom controller path
Create a Hummingbot-native directional trading controller for Chan.

### Proposed new files
- `src/hummingbot_chan/hb_strategy_v2/chan_controller.py`
- `src/hummingbot_chan/hb_strategy_v2/chan_controller_config.py`
- `tests/hb_strategy_v2/test_chan_controller.py`
- `tests/hb_strategy_v2/test_chan_controller_backtest_integration.py`

### Why this is the correct next layer
Because it lets the migrated strategy plug into:
- `BacktestingEngineBase`
- `BacktestingDataProvider`
- Hummingbot-native executor simulation

rather than expanding custom replay adapters indefinitely.

---

## 5. Proposed Controller Responsibilities

The Chan controller should:
- obtain candle/backtest market data through Hummingbot’s `market_data_provider`
- convert it into the DataFrame/window format required by `ChanSignalProvider`
- update `processed_data` with signal/features in a host-compatible way
- emit directional executor actions in the shape expected by strategy_v2 components

### Important constraint
It should not embed a second host loop.
Its role is to provide strategy logic inside Hummingbot’s host loop.

---

## 6. Proposed Config Responsibilities

The Chan controller config should define:
- `connector_name`
- `trading_pair`
- candle interval(s)
- min bars / lookback
- Chan-specific config overrides
- position-aware settings such as:
  - `max_adds`
  - `min_bars_between_adds`

### Recommendation
Separate generic host config from Chan-specific config fields clearly.

---

## 7. Data Flow Design

### Proposed host-native flow
1. `BacktestingEngineBase.run_backtesting()` creates controller using config
2. Hummingbot initializes historical candle feed through `BacktestingDataProvider`
3. Chan controller pulls candles from market data provider
4. Chan controller converts them into DataFrame input for `ChanSignalProvider`
5. Chan signal / action semantics update controller `processed_data`
6. Controller emits directional executor actions for the native backtest engine
7. Hummingbot-native simulator handles execution and result accounting

This is the first path that truly makes Hummingbot the primary host.

---

## 8. What the Controller Should Output

At minimum, the controller should surface enough information for Hummingbot-native backtesting to proceed.
This likely includes:
- reference price
- signal or directional intent
- any additional features needed by directional execution path

### Short-term design goal
The controller does not need to expose every Chan structure object.
It only needs to expose enough for host-native backtesting and debugging.

### Long-term opportunity
Later, richer features could be exposed for analytics/diagnostics.

---

## 9. Relation to Existing Native Wrapper Layer

### Existing `native_strategy.py` / `native_bridge.py`
These remain useful as:
- proof of concept,
- deterministic harness,
- debugging tools,
- fallback/transitional interfaces.

### But they should no longer define the long-term target
Once a `strategy_v2` controller path exists, the native wrapper/bridge layer should become secondary.

This is similar to how earlier Hummingbot-style glue became secondary when the native path was introduced.

---

## 10. Recommended Minimum First Milestone

### Scope
- one connector name (paper/backtest context only)
- one trading pair (`BTC-USDT`)
- one interval (`1h`)
- one custom Chan controller config
- one end-to-end run through `BacktestingEngineBase`

### Success condition
A backtest completes through the real `strategy_v2` engine path while using the migrated Chan logic as the strategy brain.

That is enough to prove the integration direction is correct.

---

## 11. Risks and Mitigations

### Risk 1: Controller lifecycle requirements are more opinionated than expected
**Mitigation:** keep existing native wrapper path as a fallback harness while adapting to controller expectations.

### Risk 2: Processed data contract is unclear
**Mitigation:** inspect existing directional trading controllers and mimic their shape minimally.

### Risk 3: Custom action semantics may not map neatly into executor actions
**Mitigation:** start with directional enter/reverse semantics and defer richer position-aware behavior if required by host-native constraints.

### Risk 4: We accidentally re-implement host behavior again
**Mitigation:** force all backtest execution flow through `BacktestingEngineBase` once the controller is wired.

---

## 12. Suggested Validation Strategy

### Validation layer 1 — Config/controller instantiation
Can the custom Chan controller config instantiate a controller cleanly in Hummingbot-native terms?

### Validation layer 2 — Processed-data update path
Can the controller use Hummingbot’s backtesting data provider and produce usable processed features?

### Validation layer 3 — Backtesting engine invocation
Can `BacktestingEngineBase.run_backtesting()` complete with the custom Chan controller?

### Validation layer 4 — Result sanity
Do native backtest outputs look structurally reasonable given known Chan behavior?

---

## 13. Acceptance Criteria

This design is successful when implementation can achieve the following:
- migrated Chan signal logic is hosted inside a `strategy_v2` controller shape,
- Hummingbot-native backtesting engine can instantiate and run that controller,
- repo-local wrapper layers are no longer the only viable host path,
- host responsibilities are increasingly delegated to Hummingbot-native infrastructure,
- the path toward actual Hummingbot-native backtest execution becomes concrete and testable.

---

## 14. Recommendation

Proceed with a narrow first milestone:
- build one Chan directional trading controller,
- one matching config,
- and one end-to-end `BacktestingEngineBase` run.

This is the cleanest route from “native-ready wrapper” to “actually hosted by Hummingbot native backtesting infrastructure.”
