from dataclasses import dataclass


@dataclass
class OrderPolicy:
    symbol: str
    connector_name: str
    order_type: str = "MARKET"
    time_in_force: str = "IOC"
