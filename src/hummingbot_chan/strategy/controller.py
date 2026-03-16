from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig
from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.risk.risk_manager import RiskManager, RiskConfig
from hummingbot_chan.strategy.result import EvaluationResult
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import ConnectorStatus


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
    ):
        self.action_resolver = action_resolver
        self.execution_guard = execution_guard
        self.risk_manager = risk_manager
        self.executor = executor
        self.position_size = position_size
        self.leverage = leverage
        self.adapter = adapter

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
