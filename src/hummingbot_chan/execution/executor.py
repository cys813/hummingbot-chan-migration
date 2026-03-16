from typing import Dict, Any, Optional
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import ExchangeOrder
from .order_policy import OrderPolicy
from .result import ExecutionResult


class Executor:
    def __init__(self, policy: OrderPolicy, adapter: Optional[PerpAdapter] = None):
        self.policy = policy
        self.adapter = adapter

    def prepare_order(
        self,
        action: ActionType,
        size: float,
        price: Optional[float] = None,
    ) -> Dict[str, Any]:
        order_type = self.policy.order_type
        side = self._map_action_to_side(action)
        reduce_only = action.is_close()

        intent = {
            "symbol": self.policy.symbol,
            "connector_name": self.policy.connector_name,
            "side": side,
            "type": order_type,
            "amount": size,
            "reduce_only": reduce_only,
        }
        if price is not None and order_type == "LIMIT":
            intent["price"] = price
        return intent

    def submit(
        self, action: ActionType, size: float, price: Optional[float] = None
    ) -> ExecutionResult:
        if self.adapter is None:
            return ExecutionResult(
                submitted=False,
                order_intent=self.prepare_order(action, size, price),
                error="No adapter configured",
            )

        intent = self.prepare_order(action, size, price)
        try:
            order = self.adapter.submit_order(
                symbol=intent["symbol"],
                side=intent["side"],
                amount=intent["amount"],
                price=price,
                reduce_only=intent["reduce_only"],
            )
            return ExecutionResult(
                submitted=True,
                order_intent=intent,
                exchange_order_id=order.order_id,
            )
        except Exception as e:
            return ExecutionResult(
                submitted=False,
                order_intent=intent,
                error=str(e),
            )

    def _map_action_to_side(self, action: ActionType) -> str:
        if action == ActionType.OPEN_LONG:
            return "BUY"
        elif action == ActionType.OPEN_SHORT:
            return "SELL"
        elif action == ActionType.CLOSE_LONG:
            return "SELL"
        elif action == ActionType.CLOSE_SHORT:
            return "BUY"
        else:
            raise ValueError(f"Unsupported action: {action}")
