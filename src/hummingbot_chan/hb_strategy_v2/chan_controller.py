"""Chan controller for strategy_v2 integration."""

from typing import Any, Dict, List, Optional

import pandas as pd

from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.hb_integration.position_action_semantics import (
    PositionActionResolver,
    PositionAwareActionType,
)
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


class MockMarketDataProvider:
    """Mock market data provider for testing.

    In production, this would be replaced by Hummingbot's actual
    MarketDataProvider from the strategy_v2 framework.
    """

    def __init__(self, candles_data: Optional[pd.DataFrame] = None):
        self.candles_data = candles_data
        self.current_idx = 0

    def get_price(self, connector_name: str, trading_pair: str) -> float:
        if self.candles_data is not None and len(self.candles_data) > 0:
            return self.candles_data["close"].iloc[-1]
        return 50000.0


class ChanController:
    """Chan directional trading controller for strategy_v2 integration.

    This controller wraps the Chan signal generation pipeline and exposes
    it in a format compatible with Hummingbot's strategy_v2 backtesting engine.

    Key interfaces:
    - update_processed_data(): Updates signal/features from Chan pipeline
    - determine_executor_actions(): Returns executor actions based on signals
    """

    def __init__(
        self,
        config: ChanControllerConfig,
        market_data_provider: Optional[MockMarketDataProvider] = None,
        actions_queue: Optional[List] = None,
    ):
        self.config = config
        self.market_data_provider = market_data_provider or MockMarketDataProvider()
        self.actions_queue = actions_queue or []

        chan_config = ChanConfig()
        self.signal_provider = ChanSignalProvider(
            config=chan_config,
            symbol=config.trading_pair,
            min_bars=config.min_bars,
        )
        self.position_resolver = PositionActionResolver(
            max_adds=config.max_adds,
            min_bars_between_adds=config.min_bars_between_adds,
        )

        self.processed_data: Dict[str, Any] = {
            "signal": 0,
            "features": pd.DataFrame(),
            "position_action": "HOLD",
            "effective_side": "FLAT",
            "entry_count": 0,
        }

    async def update_processed_data(self):
        """Update processed data based on current market state.

        This is the key method called by BacktestingEngineBase during
        backtesting. It pulls market data, runs it through the Chan
        signal pipeline, and updates processed_data with signal/features.
        """
        candles = self.market_data_provider.candles_data

        if candles is None or len(candles) < self.config.min_bars:
            self.processed_data = {
                "signal": 0,
                "features": pd.DataFrame(),
                "position_action": "HOLD",
                "effective_side": "FLAT",
                "entry_count": 0,
            }
            return

        payload = self.signal_provider.get_signal_from_df(candles)

        if payload is None:
            self.processed_data = {
                "signal": 0,
                "features": pd.DataFrame(),
                "position_action": "HOLD",
                "effective_side": self.position_resolver.state.effective_side.value,
                "entry_count": self.position_resolver.state.entry_count,
            }
            return

        raw_signal = payload.signal.value if payload.signal else None

        position_action = self.position_resolver.resolve(
            raw_signal=raw_signal,
            bar_index=len(candles) - 1,
            is_fresh_actionable=True,
        )

        signal_value = 0
        if payload.signal and hasattr(payload.signal, "value"):
            if payload.signal.value == "LONG":
                signal_value = 1
            elif payload.signal.value == "SHORT":
                signal_value = -1

        self.processed_data = {
            "signal": signal_value,
            "features": pd.DataFrame(),
            "position_action": position_action.value,
            "effective_side": self.position_resolver.state.effective_side.value,
            "entry_count": self.position_resolver.state.entry_count,
            "reason": payload.reason if payload else "",
        }

    def determine_executor_actions(self) -> List[Dict[str, Any]]:
        """Determine executor actions based on current signal.

        Returns a list of executor actions compatible with strategy_v2 expectations.
        """
        actions = []
        signal = self.processed_data.get("signal", 0)
        position_action = self.processed_data.get("position_action", "HOLD")

        if position_action in ("ENTER_LONG", "ADD_LONG"):
            actions.append(
                {
                    "action": "create",
                    "side": "BUY",
                    "signal": signal,
                }
            )
        elif position_action in ("ENTER_SHORT", "ADD_SHORT"):
            actions.append(
                {
                    "action": "create",
                    "side": "SELL",
                    "signal": signal,
                }
            )
        elif position_action in ("REVERSE_TO_LONG",):
            actions.append(
                {
                    "action": "reverse",
                    "side": "BUY",
                    "signal": signal,
                }
            )
        elif position_action in ("REVERSE_TO_SHORT",):
            actions.append(
                {
                    "action": "reverse",
                    "side": "SELL",
                    "signal": signal,
                }
            )

        return actions

    def get_status(self) -> Dict[str, Any]:
        """Get current controller status."""
        return {
            "controller_name": self.config.controller_name,
            "trading_pair": self.config.trading_pair,
            "processed_data": self.processed_data,
        }
