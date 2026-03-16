import time
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig
from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig
from hummingbot_chan.strategy.result import EvaluationResult
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import ConnectorStatus
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import OrderState


class StrategyController:
    def __init__(
        self,
        action_resolver: ActionResolver,
        execution_guard: ExecutionGuard,
        risk_manager: RiskManager,
        executor: Executor,
        position_size: float,
        leverage: int,
        adapter: PerpAdapter = None,
        state_store: StateStore = None,
    ):
        self.action_resolver = action_resolver
        self.execution_guard = execution_guard
        self.risk_manager = risk_manager
        self.executor = executor
        self.position_size = position_size
        self.leverage = leverage
        self.adapter = adapter
        self.state_store = state_store

    def evaluate(self, context: DecisionContext) -> EvaluationResult:
        if self.adapter is not None:
            health = self.adapter.fetch_health()
            if health.status != ConnectorStatus.HEALTHY:
                return EvaluationResult(
                    action=ActionType.NO_ACTION,
                    guard_passed=False,
                    guard_reason=f"connector {health.status.value}",
                    risk_passed=True,
                    risk_reason=None,
                    order_intent=None,
                    decision_reason="connector unavailable",
                )

        if context.runtime_state is not None and context.runtime_state.sync_stale:
            return EvaluationResult(
                action=ActionType.NO_ACTION,
                guard_passed=False,
                guard_reason="position state not synced",
                risk_passed=True,
                risk_reason=None,
                order_intent=None,
                decision_reason="sync stale",
            )

        if (
            context.order_state is not None
            and context.order_state.awaiting_exchange_confirmation
        ):
            in_flight = context.order_state.in_flight_order_id
            return EvaluationResult(
                action=ActionType.NO_ACTION,
                guard_passed=False,
                guard_reason="awaiting exchange confirmation",
                risk_passed=True,
                risk_reason=None,
                order_intent=None,
                decision_reason=f"pending confirmation for order {in_flight}",
            )

        action = self.action_resolver.resolve(context)

        if action == ActionType.NO_ACTION:
            return EvaluationResult(
                action=action,
                guard_passed=True,
                guard_reason=None,
                risk_passed=True,
                risk_reason=None,
                order_intent=None,
                decision_reason="no signal or hold",
            )

        guard_passed, guard_reason = self.execution_guard.can_execute(action)

        if not guard_passed:
            return EvaluationResult(
                action=action,
                guard_passed=False,
                guard_reason=guard_reason,
                risk_passed=True,
                risk_reason=None,
                order_intent=None,
                decision_reason="blocked by execution guard",
            )

        risk_passed, risk_reason = self.risk_manager.can_execute(
            action, self.position_size, self.leverage
        )

        if not risk_passed:
            return EvaluationResult(
                action=action,
                guard_passed=True,
                guard_reason=None,
                risk_passed=False,
                risk_reason=risk_reason,
                order_intent=None,
                decision_reason="blocked by risk manager",
            )

        result = self.executor.submit(action, self.position_size)
        self.execution_guard.record_action()

        if result.submitted and result.exchange_order_id and self.state_store:
            reduce_only = action.is_close()
            order_state = OrderState(
                in_flight_order_id=result.exchange_order_id,
                in_flight_order_side="BUY"
                if action == ActionType.OPEN_LONG or action == ActionType.CLOSE_SHORT
                else "SELL",
                in_flight_reduce_only=reduce_only,
                awaiting_exchange_confirmation=True,
                order_status="OPEN",
                last_action_timestamp=int(time.time()),
            )
            if reduce_only:
                order_state.pending_close_order_id = result.exchange_order_id
            else:
                order_state.pending_open_order_id = result.exchange_order_id
            self.state_store.save_order_state(order_state)

        return EvaluationResult(
            action=action,
            guard_passed=True,
            guard_reason=None,
            risk_passed=True,
            risk_reason=None,
            order_intent=result.order_intent,
            decision_reason=f"executed {action.value}"
            if result.submitted
            else f"failed: {result.error}",
        )
