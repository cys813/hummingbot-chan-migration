from typing import Optional
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.base import SignalPayload
from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import PositionState, PositionSide
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.execution.executor import Executor, OrderPolicy
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig


class ChanPerpStrategy:
    """
    Hummingbot-native strategy entrypoint.
    Lifecycle: initialize -> on_tick -> on_signal -> decide -> execute.
    Phase 1 uses StubSignalProvider.
    """

    def __init__(self, config: StrategyConfig):
        self.config = config
        self.state_store = StateStore()
        self.signal_provider = StubSignalProvider(
            symbol=config.symbol, fixed_signal=None
        )
        self.action_resolver = ActionResolver()
        self.risk_manager = RiskManager(
            config=RiskConfig(
                max_position_size=config.position_size,
                leverage_limit=config.leverage,
                min_action_interval_seconds=1,
            )
        )
        self.executor = Executor(
            policy=OrderPolicy(
                symbol=config.symbol, connector_name=config.connector_name
            )
        )
        self._current_action: Optional[str] = None

    def on_tick(self):
        """
        Called by Hummingbot on each tick.
        Orchestrates signal -> decision -> execution pipeline.
        """
        signal_payload = self.signal_provider.get_signal()
        self.state_store.save_signal_state(signal_payload)

        position_state = self.state_store.get_position_state()
        if position_state is None:
            position_state = PositionState(symbol=self.config.symbol)
            self.state_store.save_position_state(position_state)

        action = self.action_resolver.resolve(signal_payload.signal, position_state)
        self._current_action = action

        allowed, reason = self.risk_manager.can_execute(
            action, self.config.position_size, self.config.leverage
        )

        if allowed and action != "NO_ACTION":
            is_close = action == "CLOSE_POSITION"
            order_intent = self.executor.prepare_order(
                action, size=self.config.position_size, is_close=is_close
            )
            # In phase 1, we log but don't actually submit to exchange
            self._log_order_intent(order_intent)
            self.risk_manager.record_last_action()
        else:
            self._log_no_action(action, reason)

    def _log_order_intent(self, intent: dict):
        print(f"[Strategy] Order intent: {intent}")

    def _log_no_action(self, action: str, reason: str):
        print(f"[Strategy] No action: {action}, reason: {reason}")
