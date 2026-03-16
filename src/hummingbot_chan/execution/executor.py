from typing import Dict, Any, Optional
from hummingbot_chan.decision.action_types import ActionType
from .order_policy import OrderPolicy


class Executor:
    def __init__(self, policy: OrderPolicy):
        self.policy = policy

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
