# Hummingbot Chan Migration

Phase 1: Hummingbot-native perpetual futures strategy skeleton.

## Architecture

- Strategy entrypoint: `src/hummingbot_chan/strategy/chan_perp_strategy.py`
- Signal layer: `src/hummingbot_chan/signal_engine/` (stub for phase 1)
- Decision layer: `src/hummingbot_chan/decision/action_resolver.py`
- Execution layer: `src/hummingbot_chan/execution/`
- Risk layer: `src/hummingbot_chan/risk/risk_manager.py`
- State management: `src/hummingbot_chan/state/`

## Design Principles

- Phase 1 uses stub signal provider; real Chan logic will be integrated later.
- Reverse-signal policy: opposite signal closes position only; does not auto-flip.
- All state is explicit and testable.
- TDD workflow: each component has unit tests.

## Running Tests

```bash
PYTHONPATH=src pytest tests/ -v
```

## Next Steps

- Integrate with real Hummingbot connectors
- Replace stub with actual Chan signal adapter
- Add live trading guards and safety features
- Implement position tracking with exchange sync
