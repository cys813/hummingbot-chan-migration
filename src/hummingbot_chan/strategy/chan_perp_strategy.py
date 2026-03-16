import time
from typing import Optional
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.base import SignalPayload
from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import (
    PositionState,
    PositionSide,
    OrderState,
    SignalState,
)
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig
from hummingbot_chan.execution.executor import Executor, OrderPolicy
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig
from hummingbot_chan.strategy.controller import StrategyController
from hummingbot_chan.strategy.result import EvaluationResult
from hummingbot_chan.connectors.perp_adapter import PerpAdapter


class ChanPerpStrategy:
    def __init__(self, config: StrategyConfig, adapter: Optional[PerpAdapter] = None):
        self.config = config
        self._adapter = adapter
        self.state_store = StateStore()
        self.signal_provider = StubSignalProvider(
            symbol=config.symbol, fixed_signal=None
        )

        action_resolver = ActionResolver()
        execution_guard = ExecutionGuard(GuardConfig(min_action_interval_seconds=1))
        risk_manager = RiskManager(
            RiskConfig(
                max_position_size=config.position_size,
                leverage_limit=config.leverage,
            )
        )
        executor = Executor(
            OrderPolicy(symbol=config.symbol, connector_name=config.connector_name),
            adapter=adapter,
        )

        self.controller = StrategyController(
            action_resolver=action_resolver,
            execution_guard=execution_guard,
            risk_manager=risk_manager,
            executor=executor,
            position_size=config.position_size,
            leverage=config.leverage,
            adapter=adapter,
            state_store=self.state_store,
        )

        self._current_result: Optional[EvaluationResult] = None

    def on_tick(self):
        signal_payload = self.signal_provider.get_signal()
        signal_state = SignalState(
            last_signal=signal_payload.signal.value,
            signal_timestamp=int(signal_payload.timestamp.timestamp()),
            reason=signal_payload.reason,
        )
        self.state_store.save_signal_state(signal_state)

        position_state = self.state_store.get_position_state()
        if position_state is None:
            position_state = PositionState(symbol=self.config.symbol)
            self.state_store.save_position_state(position_state)

        order_state = self.state_store.get_order_state()
        if order_state is None:
            order_state = OrderState()
            self.state_store.save_order_state(order_state)

        runtime_state = self.state_store.get_runtime_state()

        context = DecisionContext(
            signal_state=signal_payload,
            position_state=position_state,
            order_state=order_state,
            runtime_state=runtime_state,
            symbol=self.config.symbol,
            now_ts=int(time.time()),
        )

        result = self.controller.evaluate(context)
        self._current_result = result

        if result.order_intent:
            self._log_order_intent(result.order_intent)
        else:
            self._log_no_action(
                result.action.value,
                result.guard_reason or result.risk_reason or result.decision_reason,
            )

    def _log_order_intent(self, intent: dict):
        print(f"[Strategy] Order intent: {intent}")

    def _log_no_action(self, action: str, reason: str):
        print(f"[Strategy] No action: {action}, reason: {reason}")
