"""Chan controller config for strategy_v2 integration."""

from typing import Optional

from pydantic import Field


class ChanControllerConfig:
    """Configuration for Chan directional trading controller.

    This config is designed to be compatible with Hummingbot's strategy_v2
    controller config pattern while carrying Chan-specific parameters.
    """

    def __init__(
        self,
        controller_name: str = "chan_controller",
        controller_type: str = "directional_trading",
        connector_name: str = "binance_perpetual",
        trading_pair: str = "BTC-USDT",
        candle_interval: str = "1h",
        min_bars: int = 50,
        max_adds: int = 3,
        min_bars_between_adds: int = 3,
    ):
        self.controller_name = controller_name
        self.controller_type = controller_type
        self.connector_name = connector_name
        self.trading_pair = trading_pair
        self.candle_interval = candle_interval
        self.min_bars = min_bars
        self.max_adds = max_adds
        self.min_bars_between_adds = min_bars_between_adds


class ChanControllerConfigModel:
    """Pydantic-style model for Chan controller config.

    Provides validation and defaults compatible with strategy_v2 expectations.
    """

    controller_name: str = Field(default="chan_controller")
    controller_type: str = Field(default="directional_trading")
    connector_name: str = Field(default="binance_perpetual")
    trading_pair: str = Field(default="BTC-USDT")
    candle_interval: str = Field(default="1h")
    min_bars: int = Field(default=50)
    max_adds: int = Field(default=3)
    min_bars_between_adds: int = Field(default=3)

    def __init__(self, **data):
        super().__init__(**data)
        self._config = ChanControllerConfig(**data)

    @property
    def config(self) -> ChanControllerConfig:
        return self._config
