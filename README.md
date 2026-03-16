# Hummingbot Chan Migration

Phase 3A: Paper/simulated perpetual connector lifecycle with staged order handling.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub for testing)
- Decision layer: `src/hummingbot_chan/decision/` (ActionResolver, DecisionContext)
- Execution layer: `src/hummingbot_chan/execution/` (Executor, ExecutionGuard)
- Risk layer: `src/hummingbot_chan/risk/risk_manager.py`
- State management: `src/hummingbot_chan/state/`
- Connectors: `src/hummingbot_chan/connectors/` (PerpAdapter contract + MockPerpAdapter + SimulatedPerpAdapter)
- Sync services: `src/hummingbot_chan/sync/` (PositionSyncService, OrderSyncService)
- Events: `src/hummingbot_chan/events/` (EventType, EventHandler)

## Phase History

- **Phase 1**: Native strategy skeleton with signal/decision/risk/execution layers
- **Phase 1.5**: Explicit action types, DecisionContext, ExecutionGuard, StrategyController
- **Phase 2**: Exchange-aware architecture with connector adapters and sync services
- **Phase 3A**: Paper/simulated perpetual lifecycle with staged order handling

## Design Principles

- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.
- Mock-driven local testing; no live connector binding yet.

## Running Tests

```bash
pytest -q
```

## Current Capabilities (Phase 3A)

- Simulated perpetual adapter with in-flight order tracking
- Lifecycle-aware order states (PENDING_SUBMIT, OPEN, FILLED, CANCELED, REJECTED)
- Event types for fill/cancel/reject flows
- Awaiting-confirmation state fields
- Controller gating on pending confirmation
- Reverse-signal close confirmation integration test

## Current Limitations

- Still uses stub signal provider; real Chan logic will be integrated later
- Uses simulated adapter for testing; real perpetual connector integration in future phase
- No live trading; purely local-testable architecture

## Next Steps

- Replace stub with actual Chan signal adapter
- Replace SimulatedPerpAdapter with real Hummingbot perpetual connector
- Implement event-driven order lifecycle with real exchange callbacks
