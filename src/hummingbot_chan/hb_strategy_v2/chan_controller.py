"""Chan controller for strategy_v2 integration."""

import asyncio
import time
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from hummingbot.data_feed.market_data_provider import MarketDataProvider

from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.execution.guard import ExecutionGuard, GuardConfig
from hummingbot_chan.hb_integration.position_action_semantics import (
    PositionActionResolver,
)
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig
from hummingbot.strategy_v2.controllers.directional_trading_controller_base import (
    DirectionalTradingControllerBase,
)
from hummingbot.strategy_v2.executors.position_executor.data_types import (
    PositionExecutorConfig,
    TripleBarrierConfig,
)
from hummingbot.strategy_v2.models.executor_actions import ExecutorAction
from hummingbot.core.data_type.common import PriceType, TradeType


class MockMarketDataProvider:
    """Mock market data provider for testing.

    In production, this would be replaced by Hummingbot's actual
    MarketDataProvider from the strategy_v2 framework.
    """

    def __init__(self, candles_data: Optional[pd.DataFrame] = None):
        self.candles_data = candles_data
        self.current_idx = 0
        self._time = 0.0
        self.ready = True

    def get_price(self, connector_name: str, trading_pair: str) -> float:
        if self.candles_data is not None and len(self.candles_data) > 0:
            return self.candles_data["close"].iloc[-1]
        return 50000.0

    def initialize_rate_sources(self, connector_pairs: List) -> None:
        """Initialize rate sources (no-op for mock)."""
        pass

    def initialize_candles_feed(self, candles_config) -> None:
        """Initialize candles feed (no-op for mock)."""
        pass

    def time(self) -> float:
        """Return current time."""
        return self._time

    def get_price_by_type(
        self, connector_name: str, trading_pair: str, price_type: Any = None
    ) -> "Decimal":
        """Return price as Decimal."""
        from decimal import Decimal

        return Decimal(str(self.get_price(connector_name, trading_pair)))


class ChanController(DirectionalTradingControllerBase):
    """Chan directional trading controller for strategy_v2 integration.

    This controller wraps the Chan signal generation pipeline and exposes
    it in a format compatible with Hummingbot's strategy_v2 backtesting engine.

    Key interfaces:
    - update_processed_data(): Updates signal/features from Chan pipeline
    - determine_executor_actions(): Returns executor actions based on signals
    - get_candles_config(): Returns candle configuration for data feed
    - to_format_status(): Returns status lines for display
    """

    def __init__(
        self,
        config: ChanControllerConfig,
        market_data_provider: Optional[MarketDataProvider] = None,
        actions_queue: Optional[asyncio.Queue] = None,
        update_interval: float = 1.0,
    ):
        # Call super().__init__ first - this sets up all native attributes
        super().__init__(
            config=config,
            market_data_provider=market_data_provider or MockMarketDataProvider(),
            actions_queue=actions_queue,
            update_interval=update_interval,
        )

        # Initialize Chan-specific components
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
        # Pass market data provider's time function for backtesting compatibility
        get_time = getattr(market_data_provider, "time", lambda: time.time())
        self.execution_guard = ExecutionGuard(GuardConfig(min_action_interval_seconds=1), get_time_func=get_time)
        self._last_created_bar_index: Optional[int] = None
        self._last_created_action_key: Optional[str] = None
        self._last_created_timestamp: Optional[float] = None

        # Populate config.candles_config for BacktestingEngineBase compatibility
        # This is required by backtesting_engine_base.py line 117
        if not config.candles_config:
            config.candles_config = self.get_candles_config()

    async def update_processed_data(self):
        if hasattr(self.market_data_provider, "candles_data"):
            candles = self.market_data_provider.candles_data
        elif hasattr(self.market_data_provider, "get_candles_df"):
            candles = self.market_data_provider.get_candles_df(
                connector_name=self.config.connector_name,
                trading_pair=self.config.trading_pair,
                interval=self.config.candle_interval,
                max_records=self.config.min_bars * 2,
            )
        else:
            candles = None

        if candles is None or len(candles) < self.config.min_bars:
            self.processed_data = {
                "signal": 0,
                "position_action": "HOLD",
                "effective_side": self.position_resolver.state.effective_side.value,
                "entry_count": self.position_resolver.state.entry_count,
                "features": pd.DataFrame(),
            }
            return

        features = self._build_features(candles)
        latest = features.iloc[-1]

        self.processed_data = {
            "signal": int(latest["signal"]),
            "position_action": latest["position_action"],
            "effective_side": latest["effective_side"],
            "entry_count": int(latest["entry_count"]),
            "features": features,
        }

    def determine_executor_actions(self) -> List[ExecutorAction]:
        """Determine executor actions based on current signal.

        Returns a list of executor actions compatible with strategy_v2 expectations.
        """
        from hummingbot.strategy_v2.models.executor_actions import (
            CreateExecutorAction,
            StopExecutorAction,
        )
        from hummingbot.core.data_type.common import PriceType, TradeType

        actions = []

        position_action = self.processed_data.get("position_action", "HOLD")
        signal = int(self.processed_data.get("signal", 0) or 0)
        if position_action == "HOLD":
            if signal > 0:
                position_action = "ENTER_LONG"
            elif signal < 0:
                position_action = "ENTER_SHORT"

        bar_index = self._extract_bar_index()

        # 1. REVERSE: stop all active executors, then create reverse position
        if position_action in ("REVERSE_TO_SHORT", "REVERSE_TO_LONG"):
            for executor in self.executors_info:
                if getattr(executor, "is_active", False):
                    actions.append(
                        StopExecutorAction(
                            controller_id=self.config.id,
                            executor_id=executor.id,
                            keep_position=False,
                        )
                    )
            can_create, reason_or_key = self._can_create_executor(
                position_action=position_action,
                signal=signal,
                bar_index=bar_index,
            )
            if can_create:
                trade_type = TradeType.BUY if "LONG" in position_action else TradeType.SELL
                actions.append(
                    CreateExecutorAction(
                        controller_id=self.config.id,
                        executor_config=self.get_executor_config(
                            trade_type=trade_type,
                            price=self.market_data_provider.get_price_by_type(
                                self.config.connector_name,
                                self.config.trading_pair,
                                PriceType.MidPrice,
                            ),
                            amount=self._get_executor_amount(),
                        ),
                    )
                )
                self._record_action_metadata(bar_index, reason_or_key)
            return actions

        # 2. ADD: create add executor (does not check for existing same-side active executors)
        if position_action in ("ADD_LONG", "ADD_SHORT"):
            can_create, reason_or_key = self._can_create_executor(
                position_action=position_action,
                signal=signal,
                bar_index=bar_index,
            )
            if can_create:
                trade_type = TradeType.BUY if position_action == "ADD_LONG" else TradeType.SELL
                actions.append(
                    CreateExecutorAction(
                        controller_id=self.config.id,
                        executor_config=self.get_executor_config(
                            trade_type=trade_type,
                            price=self.market_data_provider.get_price_by_type(
                                self.config.connector_name,
                                self.config.trading_pair,
                                PriceType.MidPrice,
                            ),
                            amount=self._get_executor_amount(),
                        ),
                    )
                )
                self._record_action_metadata(bar_index, reason_or_key)
            return actions

        # 3. ENTER: open new position (checks for existing same-side active executors)
        if position_action in ("ENTER_LONG", "ENTER_SHORT"):
            bar_index = self._extract_bar_index()
            can_create, reason_or_key = self._can_create_executor(
                position_action=position_action,
                signal=signal,
                bar_index=bar_index,
            )
            if not can_create:
                return actions

            existing_active = self._get_active_executors()
            if existing_active:
                same_side = self._count_active_same_side(position_action, existing_active)
                max_per_side = int(getattr(self.config, "max_executors_per_side", 1) or 1)
                if same_side >= max_per_side:
                    return actions
                if same_side > 0:
                    return actions

            actions.append(
                CreateExecutorAction(
                    controller_id=self.config.id,
                    executor_config=self.get_executor_config(
                        trade_type=TradeType.BUY if position_action == "ENTER_LONG" else TradeType.SELL,
                        price=self.market_data_provider.get_price_by_type(
                            self.config.connector_name,
                            self.config.trading_pair,
                            PriceType.MidPrice,
                        ),
                        amount=self._get_executor_amount(),
                    ),
                )
            )
            self._record_action_metadata(bar_index, reason_or_key)
            return actions

        # 4. Other cases (pure HOLD): no action
        return actions

    def _build_features(self, candles: pd.DataFrame) -> pd.DataFrame:
        features = candles.copy().reset_index(drop=True)
        if "timestamp" not in features.columns:
            features["timestamp"] = range(len(features))

        self.position_resolver.reset()
        signal_values = []
        position_actions = []
        effective_sides = []
        entry_counts = []

        for idx in range(len(features)):
            window = features.iloc[: idx + 1]
            signal_value = 0
            position_action_value = "HOLD"

            if len(window) >= self.config.min_bars:
                payload = self.signal_provider.get_signal_from_df(window)
                raw_signal = payload.signal.value if payload and payload.signal else None
                if raw_signal == "LONG":
                    signal_value = 1
                elif raw_signal == "SHORT":
                    signal_value = -1

                resolved_action = self.position_resolver.resolve(
                    raw_signal=raw_signal,
                    bar_index=idx,
                    is_fresh_actionable=signal_value != 0,
                )
                position_action_value = resolved_action.value

            signal_values.append(signal_value)
            position_actions.append(position_action_value)
            effective_sides.append(self.position_resolver.state.effective_side.value)
            entry_counts.append(self.position_resolver.state.entry_count)

        features["signal"] = signal_values
        features["position_action"] = position_actions
        features["effective_side"] = effective_sides
        features["entry_count"] = entry_counts
        return features[["timestamp", "signal", "position_action", "effective_side", "entry_count"]]

    def _get_executor_amount(self) -> "Decimal":
        from decimal import Decimal

        price = self.market_data_provider.get_price_by_type(
            self.config.connector_name,
            self.config.trading_pair,
            PriceType.MidPrice,
        )
        return (
            self.config.total_amount_quote
            / price
            / Decimal(str(self.config.max_executors_per_side))
        )

    def _extract_bar_index(self) -> Optional[int]:
        features = self.processed_data.get("features")
        if isinstance(features, pd.DataFrame) and not features.empty:
            last_row = features.iloc[-1]
            bar_index = last_row.get("bar_index")
            if bar_index is None:
                timestamp = last_row.get("timestamp")
                if isinstance(timestamp, (int, float)):
                    return int(timestamp)
                return None
            try:
                return int(bar_index)
            except (TypeError, ValueError):
                return None
        return None

    def _get_active_executors(self) -> List[Any]:
        return [executor for executor in self.executors_info if getattr(executor, "is_active", False)]

    def _count_active_same_side(self, position_action: str, active_executors: List[Any]) -> int:
        if position_action == "ENTER_LONG":
            return sum(
                1
                for executor in active_executors
                if getattr(executor, "side", None) in (TradeType.BUY, "BUY", "LONG")
            )
        if position_action == "ENTER_SHORT":
            return sum(
                1
                for executor in active_executors
                if getattr(executor, "side", None) in (TradeType.SELL, "SELL", "SHORT")
            )
        return 0

    def _record_action_metadata(self, bar_index: Optional[int], action_key: str):
        """记录创建执行器的元数据，用于去重"""
        self._last_created_action_key = action_key
        self._last_created_bar_index = bar_index
        self._last_created_timestamp = time.time()
        self.execution_guard.record_action()

    def _can_create_executor(
        self,
        position_action: str,
        signal: int = 0,
        bar_index: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """检查是否可以创建执行器

        支持的 action: ENTER_*, ADD_*, REVERSE_TO_*
        """
        valid_actions = ("ENTER_LONG", "ENTER_SHORT", "ADD_LONG", "ADD_SHORT", "REVERSE_TO_LONG", "REVERSE_TO_SHORT")
        if position_action not in valid_actions:
            return False, f"not an actionable type: {position_action}"

        guard_passed, guard_reason = self.execution_guard.can_execute(position_action)
        if not guard_passed:
            return False, guard_reason or "cooldown active"

        action_key = f"{self.config.id}:{self.config.trading_pair}:{position_action}:{bar_index}:{signal}"
        if action_key == self._last_created_action_key:
            return False, "duplicate action key"

        # REVERSE 和 ADD 动作在同一 bar 上应该允许创建（先停后开 / 加仓逻辑），不检查 duplicate bar index
        if position_action not in ("REVERSE_TO_LONG", "REVERSE_TO_SHORT", "ADD_LONG", "ADD_SHORT"):
            if (
                self._last_created_bar_index is not None
                and bar_index is not None
                and bar_index == self._last_created_bar_index
            ):
                return False, "duplicate bar index"

        return True, action_key

    def get_candles_config(self) -> List:
        """Return candle configuration for this controller."""
        from hummingbot.data_feed.candles_feed.data_types import CandlesConfig

        return [
            CandlesConfig(
                connector=self.config.connector_name,
                trading_pair=self.config.trading_pair,
                interval=self.config.candle_interval,
                max_records=self.config.min_bars * 2,
            )
        ]

    def to_format_status(self) -> List[str]:
        """Return status lines for display."""
        return []

    def get_executor_config(self, trade_type, price, amount):
        """Get the executor config based on the trade_type, price and amount."""
        return PositionExecutorConfig(
            timestamp=self.market_data_provider.time(),
            connector_name=self.config.connector_name,
            trading_pair=self.config.trading_pair,
            side=trade_type,
            entry_price=price,
            amount=amount,
            triple_barrier_config=self.config.triple_barrier_config,
            leverage=self.config.leverage,
        )

    # Preserve backward-compatible method
    def get_status(self) -> Dict[str, Any]:
        """Get current controller status (backward compatibility)."""
        return {
            "controller_name": self.config.controller_name,
            "trading_pair": self.config.trading_pair,
            "processed_data": self.processed_data,
        }
