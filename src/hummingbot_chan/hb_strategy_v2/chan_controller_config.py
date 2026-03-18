"""Chan controller config for strategy_v2 integration."""

from decimal import Decimal
from typing import List, Optional

from pydantic import Field, field_validator

from hummingbot.data_feed.candles_feed.data_types import CandlesConfig
from hummingbot.strategy_v2.controllers.directional_trading_controller_base import (
    DirectionalTradingControllerConfigBase,
)
from hummingbot.strategy_v2.executors.position_executor.data_types import (
    TrailingStop,
)


class ChanControllerConfig(DirectionalTradingControllerConfigBase):
    """Configuration for Chan directional trading controller.

    This config inherits from Hummingbot's DirectionalTradingControllerConfigBase
    to provide native strategy_v2 compatibility while carrying Chan-specific parameters.
    """

    # Controller identity
    controller_name: str = Field(default="chan_controller")
    controller_type: str = Field(default="directional_trading")
    # Override trading_pair default to match legacy expectation
    trading_pair: str = Field(default="BTC-USDT")
    connector_name: str = Field(default="binance_perpetual")

    # Candles config - required by BacktestingEngineBase
    candles_config: List[CandlesConfig] = Field(
        default_factory=list,
        description="List of candles configurations for data feed",
    )

    # Chan-calibrated directional defaults
    stop_loss: Optional[Decimal] = Field(default=Decimal("0.05"), gt=0)
    take_profit: Optional[Decimal] = Field(default=Decimal("0.05"), gt=0)
    time_limit: Optional[int] = Field(default=3600, gt=0)

    # Chan-specific parameters (not in native base)
    candle_interval: str = Field(
        default="15m",
        description="Candle interval for Chan signal computation",
    )
    min_bars: int = Field(
        default=50,
        description="Minimum bars required before generating signals",
    )
    max_adds: int = Field(
        default=3,
        description="Maximum number of position adds allowed",
    )
    min_bars_between_adds: int = Field(
        default=3,
        description="Minimum bars between position adds",
    )

    # Set module for dynamic controller loading
    __module__: str = "hummingbot_chan.hb_strategy_v2.chan_controller"

    def __init__(self, **data):
        # Generate unique id if not provided
        if "id" not in data or not data.get("id"):
            from hummingbot.strategy_v2.utils.common import generate_unique_id

            data["id"] = generate_unique_id()
        super().__init__(**data)

    def get_controller_class(self):
        """Return the controller class for this config.

        This method is called by BacktestingEngineBase to get the controller class.
        """
        from hummingbot_chan.hb_strategy_v2.chan_controller import ChanController

        return ChanController
