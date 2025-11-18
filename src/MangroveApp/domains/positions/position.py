import uuid
from typing import List, Dict

from MangroveApp.domains.positions.order import Order, OrderStatus
from MangroveApp.utils.structured_logger import get_structured_logger
from datetime import datetime
from MangroveApp.domains.indicators.signal_interface import SignalInterface

position_logger = get_structured_logger(__name__)


class Position:
    positions: Dict[str, "Position"] = {}

    def __init__(
        self,
        asset: str,
        exchange: str,
        position_size: float,
        max_risk_dollars: float = None,
        entry_price: float = None,
        stop_loss_price: float = None,
        take_profit_price: float = None,
        risk_per_unit: float = None,
        reward_per_unit: float = None,
        strategy: SignalInterface = None,
        total_trade_risk: float = None,
        total_trade_reward: float = None,
    ):
        self.id = str(uuid.uuid4())
        self.asset = asset
        self.exchange = exchange
        self.entry_price = entry_price
        self.exit_price = None
        self.position_size = position_size
        self.cost = None
        self.open = False
        self.value_at_close = None
        self.orders: List[Order] = []
        self.max_risk_dollars = max_risk_dollars
        self.stop_loss_price = stop_loss_price
        self.take_profit_price = take_profit_price
        self.risk_per_unit = risk_per_unit
        self.reward_per_unit = reward_per_unit
        self.total_trade_risk = total_trade_risk
        self.total_trade_reward = total_trade_reward
        self.exit_reason = None  # "SL" | "TP" | "MN"
        self.logged = False
        self.created_at = datetime.now()
        self.entry_timestamp = None
        self.exit_timestamp = None
        self.strategy = strategy
        Position.positions[self.id] = self
        position_logger.debug(f"Creating position: {self}")

    def add_order(self, order: Order):
        """Add an order to the position."""
        position_logger.debug(
            f"Adding order <{order.id[:8]}> to position <{self.id[:8]}>"
        )
        self.orders.append(order)

    def open_position(self, entry_price: float):
        """Open the position with the entry price."""
        self.open = True
        self.entry_price = entry_price
        self.entry_timestamp = datetime.now()
        self.cost = entry_price * self.position_size
        position_logger.debug(f"Opening position: {self}")

    def close(self, close_price: float):
        """Close the position."""
        position_logger.debug(f"Closing position: {self}")
        self.open = False
        self.value_at_close = close_price * self.position_size
        self.exit_price = close_price
        self.exit_timestamp = datetime.now()
        # Cancel any pending or inactive orders
        orders_to_cancel = []
        for order in self.orders:
            if order.status in [OrderStatus.PENDING, OrderStatus.INACTIVE]:
                orders_to_cancel.append(order)
        return orders_to_cancel

    def __repr__(self):
        return (
            f"Position(id={self.id[:8]}, asset={self.asset}, entry_price={self.entry_price}, "
            f"size={self.position_size}, cost={self.cost}, max_risk_dollars={self.max_risk_dollars}, "
            f"stop_loss={self.stop_loss_price}, take_profit={self.take_profit_price}, "
            f"risk_per_unit={self.risk_per_unit}, reward_per_unit={self.reward_per_unit}, "
            f"total_risk={self.total_trade_risk}, total_reward={self.total_trade_reward}, open={self.open})"
        )
