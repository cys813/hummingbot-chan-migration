# Hummingbot Chan Migration

Phase 5: Chan signal bridge with file-based external signal ingestion.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub + file bridge)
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
- **Phase 5**: Chan signal bridge with file-based external signal ingestion

## Design Principles

- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.
- Paper/sandbox-first; not production-live-ready.
- Execution host decoupled from Chan computation.
- Safe failure for stale/invalid/mismatched external signals.

## Running Tests

```bash
pytest -q
```

## Current Capabilities (Phase 5)

- Signal contract: versioned `ChanSignalContract` model
- Signal validator: validates version, symbol, timestamp freshness, signal value
- File bridge: reads signals from JSON files, safe handling for missing/malformed files
- Runtime state: tracks signal ingestion (last_signal_id, timestamp, source, validation errors)
- External signal path: strategy can use bridge + validator instead of stub
- No-action on invalid: stale/invalid/mismatched signals result in no-action with error tracking

## Signal Contract

```json
{
    "version": "1",
    "signal_id": "abc-123",
    "symbol": "BTC-USDT",
    "signal": "LONG",
    "timestamp": 9999999999,
    "source": "chan",
    "reason": "optional",
    "confidence": 0.95
}
```

## Migration Boundary

The original quant system's Chan computation runs externally. This repository serves as the execution host:
- Original system writes signals to a JSON file
- This repository reads via `FileSignalBridge`, validates, and executes
- Reverse-signal close-only semantics preserved

## Current Limitations

- File bridge is the only implemented bridge (future: API, queue)
- Paper mode only; live trading requires further integration

## Next Steps

- Implement additional bridge types (API, message queue)
- Add production-ready safety features
- Implement full live connector binding
