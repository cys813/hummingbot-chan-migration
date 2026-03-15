from typing import Dict, Any, Optional
from .order_policy import OrderPolicy


class Executor:
    """
    Converts normalized action into exchange-facing order instructions.
    Maps OPEN_LONG/SHORT/CLOSE to Hummingbot order parameters.
    """

    def __init__(self, policy: OrderPolicy):
        self.policy = policy

    def prepare_order(
        self,
        action: str,
        size: float,
        price: Optional[float] = None,
        is_close: bool = False,
    ) -> Dict[str, Any]:
        order_type = self.policy.order_type
        side = self._map_action_to_side(action, is_close)
        reduce_only = is_close or action == "CLOSE_POSITION"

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

    def _map_action_to_side(self, action: str, is_close: bool) -> str:
        if action == "OPEN_LONG":
            return "BUY"
        elif action == "OPEN_SHORT":
            return "SELL"
        elif action == "CLOSE_POSITION":
            # For close, side depends on current position; caller provides is_close flag
            # In full integration, we'd query position side; here we rely on context
            return "BUY" if is_close else "SELL"
        else:
            raise ValueError(f"Unsupported action: {action}")
