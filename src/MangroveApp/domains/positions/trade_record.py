from dataclasses import dataclass
from datetime import datetime


@dataclass
class TradeRecord:
    trade_id: str
    outcome: str  # "win" or "loss"
    profit_loss: float
    asset: str
    exchange: str
    entry_price: float
    exit_price: float
    position_size: float
    beginning_balance: float
    ending_balance: float
    created_timestamp: datetime
    entry_timestamp: datetime
    exit_timestamp: datetime
    strategy: str
