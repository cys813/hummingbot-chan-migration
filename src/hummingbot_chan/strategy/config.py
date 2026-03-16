from dataclasses import dataclass


@dataclass
class StrategyConfig:
    connector_name: str
    symbol: str
    leverage: int = 1
    position_size: float = 1.0
