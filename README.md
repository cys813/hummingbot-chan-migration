# Hummingbot Chan Migration

Phase 4: Paper/live connector binding architecture with trading mode policies.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub for testing)
- Decision layer: `src/hummingbot_chan/decision/` (ActionResolver, DecisionContext)
- Execution layer: `src/hummingbot_chan/execution/` (Executor, ExecutionGuard)
- Risk layer: `src/hummingbot_chan/risk/risk_manager.py`
- State management: `src/hummingbot_chan/state/`
- Connectors: `src/hummingbot_chan/connectors/` (PerpAdapter contracts + implementations)
- Sync services: `src/hummingbot_chan/sync/` (PositionSyncService, OrderSyncService)
- Events: `src/hummingbot_chan/events/` (EventType, EventHandler, EventTranslator)
- Strategy: `src/hummingbot_chan/strategy/` (mode, runtime_binding, controller)

## Phase History

- **Phase 1**: Native strategy skeleton with signal/decision/risk/execution layers
- **Phase 1.5**: Explicit action types, DecisionContext, ExecutionGuard, StrategyController
- **Phase 2**: Exchange-aware architecture with connector adapters and sync services
- **Phase 3A**: Paper/simulated perpetual lifecycle with staged order handling
- **Phase 4**: Paper/live connector binding with trading mode policies

## Design Principles

- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.
- Paper/sandbox-first; not production-live-ready.

## Running Tests

```bash
pytest -q
```

## Current Capabilities (Phase 4)

- Trading modes: SIMULATED, PAPER, LIVE
- HummingbotPerpAdapter skeleton for real connector binding
- EventTranslator for connector callback normalization
- RuntimeBinding layer for mode/adapter/event wiring
- Connector-aware runtime state fields
- Paper-mode integration tests

## Current Limitations

- Still uses stub signal provider; real Chan logic will be integrated later
- Paper mode only; live trading requires further integration

## Next Steps

- Replace stub with actual Chan signal adapter
- Implement full live connector binding
- Add production-ready safety features
