import time
from datetime import datetime
from typing import Optional
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.base import SignalPayload, Signal
from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.signal_engine.bridge import SignalBridge
from hummingbot_chan.signal_engine.validator import SignalValidator
from hummingbot_chan.signal_engine.contract import ChanSignalContract
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import (
    PositionState,
    PositionSide,
    OrderState,
    SignalState,
    StrategyRuntimeState,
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
    def __init__(
        self,
        config: StrategyConfig,
        adapter: Optional[PerpAdapter] = None,
        signal_bridge: Optional[SignalBridge] = None,
        signal_validator: Optional[SignalValidator] = None,
    ):
        self.config = config
        self._adapter = adapter
        self.signal_bridge = signal_bridge
        self.signal_validator = signal_validator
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

    def _has_external_signal_path(self) -> bool:
        return self.signal_bridge is not None

    def _fetch_and_validate_external_signal(self) -> Optional[ChanSignalContract]:
        if not self.signal_bridge:
            return None

        raw_signal = self.signal_bridge.fetch_signal()
        if raw_signal is None:
            return None

        if self.signal_validator:
            valid, reason = self.signal_validator.validate(raw_signal)
            if not valid:
                runtime_state = self.state_store.get_runtime_state()
                if runtime_state is None:
                    runtime_state = StrategyRuntimeState(symbol=self.config.symbol)
                runtime_state.last_signal_id = raw_signal.signal_id
                runtime_state.last_signal_timestamp = raw_signal.timestamp
                runtime_state.last_signal_source = raw_signal.source
                runtime_state.last_signal_validation_error = reason
                runtime_state.signal_stale = True
                self.state_store.save_runtime_state(runtime_state)
                return None

        runtime_state = self.state_store.get_runtime_state()
        if runtime_state is None:
            runtime_state = StrategyRuntimeState(symbol=self.config.symbol)
        runtime_state.last_signal_id = raw_signal.signal_id
        runtime_state.last_signal_timestamp = raw_signal.timestamp
        runtime_state.last_signal_source = raw_signal.source
        runtime_state.last_signal_validation_error = None
        runtime_state.signal_stale = False
        self.state_store.save_runtime_state(runtime_state)

        return raw_signal

    def _convert_to_signal_payload(self, contract: ChanSignalContract) -> SignalPayload:
        return SignalPayload(
            symbol=contract.symbol,
            timestamp=datetime.fromtimestamp(contract.timestamp),
            signal=Signal(contract.signal),
            reason=contract.reason or f"external signal from {contract.source}",
            confidence=contract.confidence,
        )

    def on_tick(self):
        external_contract = self._fetch_and_validate_external_signal()

        if external_contract is not None:
            signal_payload = self._convert_to_signal_payload(external_contract)
        else:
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
