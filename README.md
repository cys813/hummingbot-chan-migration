# Hummingbot Chan Migration

Phase 2: Exchange-aware perpetual futures strategy with mock-driven connector integration.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub for testing)
- Decision layer: `src/hummingbot_chan/decision/` (ActionResolver, DecisionContext)
- Execution layer: `src/hummingbot_chan/execution/` (Executor, ExecutionGuard)
- Risk layer: `src/hummingbot_chan/risk/risk_manager.py`
- State management: `src/hummingbot_chan/state/`
- Connectors: `src/hummingbot_chan/connectors/` (PerpAdapter contract + MockPerpAdapter)
- Sync services: `src/hummingbot_chan/sync/` (PositionSyncService, OrderSyncService)
- Events: `src/hummingbot_chan/events/` (EventType, EventHandler)

## Design Principles

- Phase 1.5: Explicit action types, DecisionContext, ExecutionGuard, StrategyController
- Phase 2: Exchange-aware architecture with connector adapters and sync services
- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.
- Mock-driven local testing; no live connector binding yet.

## Running Tests

```bash
pytest -q
```

## Current Limitations

- Still uses stub signal provider; real Chan logic will be integrated later
- Uses MockPerpAdapter for testing; real perpetual connector integration in future phase
- No live trading; purely local-testable architecture

## Next Steps

- Replace stub with actual Chan signal adapter
- Replace MockPerpAdapter with real Hummingbot perpetual connector
- Add position tracking with exchange sync
- Implement event-driven order lifecycle
