from __future__ import annotations
import uuid
from enum import Enum
from typing import List
from typing import TYPE_CHECKING, Optional
from datetime import datetime

if TYPE_CHECKING:
    from MangroveApp.domains.positions.position import Position

from MangroveApp.utils.structured_logger import get_structured_logger

order_logger = get_structured_logger(__name__)


class OrderStatus(Enum):
    INACTIVE = "inactive"
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    TRAILING = "trailing"


class Order:
    def __init__(
        self,
        asset: str,
        order_type: OrderType,
        price: Optional[float],
        position_size: float,
        position_id: str,
        position: Optional["Position"] = None,
        related_orders: Optional[List["Order"]] = None,
    ):
        self.id = str(uuid.uuid4())
        self.asset = asset
        self.order_type = order_type
        self.price = price  # None for market orders
        self.position_size = position_size
        self.position_id = position_id
        self.position = position
        self.status = OrderStatus.INACTIVE
        self.related_orders = related_orders or []
        self.history = {
            "created": datetime.now(),
            "activated": None,
            "filled": None,
            "cancelled": None,
        }
        order_logger.debug(f"Creating order: {self}")

    def activate(self):
        """Mark the order as pending."""
        if self.status == OrderStatus.INACTIVE:
            self.status = OrderStatus.PENDING
            self.history["activated"] = datetime.now()
            order_logger.debug(f"Activating order: {self}")
        return self

    def fill(self, fill_price: float):
        order_logger.debug(f"Filling order: {self}")
        """Mark the order as filled at the given price."""
        self.status = OrderStatus.FILLED
        self.price = fill_price  # Update price for market orders or actual fill
        self.history["filled"] = datetime.now()
        return self

    def cancel(self):
        """Cancel the order."""
        order_logger.debug(f"Cancelling order: {self}")
        self.status = OrderStatus.CANCELLED
        self.history["cancelled"] = datetime.now()
        return self

    def __repr__(self):
        return (
            f"Order(id={self.id[:8]}, asset={self.asset}, type={self.order_type.value}, "
            f"price={self.price}, size={self.position_size}, status={self.status.value})"
        )
