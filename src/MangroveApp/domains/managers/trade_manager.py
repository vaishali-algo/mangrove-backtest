from typing import Dict, Optional
from MangroveApp.domains.indicators.signal_interface import SignalInterface
from MangroveApp.domains.positions.position import Position
from MangroveApp.domains.positions.order import Order, OrderType, OrderStatus

from MangroveApp.utils.structured_logger import get_structured_logger

trade_manager_logger = get_structured_logger(__name__)


class TradeManager:
    def __init__(self):
        self.positions: Dict[str, Position] = Position.positions
        self.closed_positions = {}
        self.orders: Dict[str, Order] = {}
        self.filled_orders = {}
        self.cancelled_orders = {}
        trade_manager_logger.debug("Initializing TradeManager")

    def create_trade(
        self,
        asset: str,
        exchange: str,
        order_type: OrderType,
        entry_price: Optional[float],
        position_size: float,
        strategy: SignalInterface = None,
        sl_price: Optional[float] = None,
        tp_price: Optional[float] = None,
        max_risk_dollars: float = None,
        risk_per_unit: float = None,
        reward_per_unit: float = None,
        total_trade_risk: float = None,
        total_trade_reward: float = None,
    ) -> Position:
        """Create a bracket trade with an entry order (market or limit) and optional SL/TP.

        Args:
            asset: Asset to trade (e.g., "BTC").
            order_type: Type of entry order (MARKET or LIMIT).
            entry_price: Desired entry price (None for market orders).
            position_size: Size of the position.
            sl_price: Stop loss price.
            tp_price: Take profit price.
            max_risk_dollars: Maximum risk in dollars.
            risk_per_unit: Risk per unit.
            reward_per_unit: Reward per unit.
            total_trade_risk: Total risk of the trade.
            total_trade_reward: Total reward if take profit is hit.

        Returns:
            Position object.
        """
        trade_manager_logger.debug(
            f"Creating bracket trade for {asset}, type={order_type.value}"
        )

        # --- VALIDATION --- #
        if sl_price is not None and sl_price >= entry_price:
            raise ValueError(
                f"Stop loss price must be below entry price. Given SL={sl_price}, Entry={entry_price}"
            )

        if tp_price is not None and tp_price <= entry_price:
            raise ValueError(
                f"Take profit price must be above entry price. Given TP={tp_price}, Entry={entry_price}"
            )

        # Create the position with trade information
        position = Position(
            asset=asset,
            exchange=exchange,
            strategy=strategy,
            position_size=position_size,
            max_risk_dollars=max_risk_dollars,
            entry_price=entry_price,
            stop_loss_price=sl_price,
            take_profit_price=tp_price,
            risk_per_unit=risk_per_unit,
            reward_per_unit=reward_per_unit,
            total_trade_risk=total_trade_risk,
            total_trade_reward=total_trade_reward,
        )

        # Create entry order (market or limit)
        entry_order = Order(
            asset=asset,
            order_type=order_type,
            price=entry_price,  # None for market orders
            position_size=position_size,
            position_id=position.id,
            position=position,
        )
        # Market orders are immediately pending; limit orders start inactive
        if order_type == OrderType.MARKET:
            entry_order.activate()
        else:
            entry_order.activate()  # Assuming limit order is ready to be evaluated
        position.add_order(entry_order)
        self.orders[entry_order.id] = entry_order

        # Create stop-loss order if specified
        sl_order = None
        if sl_price is not None:
            sl_order = self.create_stop_loss(position, sl_price)

        # Create take-profit order if specified
        tp_order = None
        if tp_price is not None:
            tp_order = self.create_take_profit(position, tp_price)

        # Link SL and TP orders if both exist
        if sl_order and tp_order:
            sl_order.related_orders.append(tp_order)
            tp_order.related_orders.append(sl_order)

        return position

    def create_stop_loss(self, position: Position, sl_price: float):
        sl_order = Order(
            asset=position.asset,
            order_type=OrderType.STOP_LOSS,
            price=sl_price,
            position_size=position.position_size,
            position_id=position.id,
            position=position,
        )
        position.add_order(sl_order)
        self.orders[sl_order.id] = sl_order
        return sl_order

    def create_take_profit(self, position: Position, tp_price: float):
        tp_order = Order(
            asset=position.asset,
            order_type=OrderType.TAKE_PROFIT,
            price=tp_price,
            position_size=position.position_size,
            position_id=position.id,
            position=position,
        )
        position.add_order(tp_order)
        self.orders[tp_order.id] = tp_order
        return tp_order

    def evaluate_orders(self, current_prices: Dict[str, float]):
        """Evaluate all orders against the current market price to determine fills."""
        trade_manager_logger.debug(
            f"Evaluating orders with current prices: {current_prices}"
        )

        for order in list(self.orders.values()):
            if order.status != OrderStatus.PENDING:
                trade_manager_logger.debug(
                    f"Skipping order <{order.id[:8]}> status={order.status.value}"
                )
                continue

            current_price = current_prices.get(order.asset)
            if current_price is None:
                trade_manager_logger.debug(
                    f"No price update for asset {order.asset}, skipping order {order.id[:8]}"
                )
                continue

            trade_manager_logger.debug(f"Checking order: {order}")
            position = self.positions.get(order.position_id)
            if not position:
                trade_manager_logger.error(
                    f"No position found for order <{order.id[:8]}>"
                )
                continue

            should_fill = False
            fill_price = current_price

            if order.order_type == OrderType.MARKET:
                should_fill = True
            elif order.order_type == OrderType.LIMIT and current_price <= order.price:
                should_fill = True
                fill_price = order.price
            elif (
                order.order_type == OrderType.STOP_LOSS and current_price <= order.price
            ):
                should_fill = True
            elif (
                order.order_type == OrderType.TAKE_PROFIT
                and current_price >= order.price
            ):
                should_fill = True

            if should_fill:
                trade_manager_logger.debug(
                    f"Filling order {order.id[:8]} at {fill_price}"
                )
                self.process_order_fill(order.id, fill_price)
            else:
                trade_manager_logger.debug(f"Order {order.id[:8]} not filled")

    def process_order_fill(self, order_id: str, fill_price: float):
        """Process an order fill, updating position and related orders."""
        if order_id not in self.orders:
            trade_manager_logger.error(f"Order {order_id[:8]} not found")
            raise ValueError(f"Order {order_id} not found")

        order = self.orders[order_id]
        if order.status != OrderStatus.PENDING:
            trade_manager_logger.debug(
                f"Order {order_id[:8]} must be pending to be processed. Status: {order.status.value}"
            )
            return

        position = self.positions.get(order.position_id)
        if position is None:
            trade_manager_logger.error(f"No position found for order {order.id[:8]}")
            return

        trade_manager_logger.debug(
            f"Processing fill for order {order_id[:8]} at price {fill_price}"
        )
        order.fill(fill_price)
        self.filled_orders[order_id] = self.orders.pop(order_id)

        # Handle Entry Orders
        if (
            order.order_type in [OrderType.MARKET, OrderType.LIMIT]
            and not position.open
        ):
            trade_manager_logger.debug(
                f"Entry order filled, opening position {position.id[:8]}"
            )
            position.open_position(fill_price)
            # Check if there are SL/TP orders to activate
            inactive_orders = [
                o for o in position.orders if o.status == OrderStatus.INACTIVE
            ]
            if not inactive_orders:
                trade_manager_logger.debug(
                    f"No SL/TP orders for position {position.id[:8]}"
                )
            else:
                for pos_order in inactive_orders:
                    if pos_order.order_type in [
                        OrderType.STOP_LOSS,
                        OrderType.TAKE_PROFIT,
                    ]:
                        trade_manager_logger.debug(
                            f"Activating order {pos_order.id[:8]} ({pos_order.order_type.value})"
                        )
                        pos_order.activate()

        # Handle Exit Orders
        elif order.order_type == OrderType.MARKET and position.open:
            trade_manager_logger.debug(
                f"Manual MARKET exit for position {position.id[:8]}"
            )
            position.exit_reason = "MANUAL"
            orders_to_cancel = position.close(fill_price)
            for cancelled_order in orders_to_cancel:
                self.cancel_order(cancelled_order.id)

        # SL/TP Exit
        elif order.order_type in [OrderType.STOP_LOSS, OrderType.TAKE_PROFIT]:
            reason = "SL" if order.order_type == OrderType.STOP_LOSS else "TP"
            print(f"Position {order.position.id} hit {reason} at {fill_price}")
            trade_manager_logger.debug(
                f"{reason} order filled, closing position {position.id[:8]}"
            )
            position.exit_reason = reason
            orders_to_cancel = position.close(fill_price)
            for cancelled_order in orders_to_cancel:
                self.cancel_order(cancelled_order.id)

            # Cancel counterpart order
            for related_order in order.related_orders:
                if related_order.id in self.orders:
                    trade_manager_logger.debug(
                        f"Canceling related order {related_order.id[:8]}"
                    )
                    self.cancel_order(related_order.id)

    def exit_position(self, position_id: str, exit_price: float):
        """Manually exit an open position at a specified price."""
        position = self.positions.get(position_id)
        if not position or not position.open:
            trade_manager_logger.warning(
                f"Position {position_id[:8]} not found or not open."
            )
            return

        # Prevent duplicate exits
        if any(
            o
            for o in self.orders.values()
            if o.position_id == position_id
            and o.order_type == OrderType.MARKET
            and o.status == OrderStatus.PENDING
        ):
            trade_manager_logger.info(
                f"Exit order already exists for position {position_id[:8]}"
            )
            return

        exit_order = Order(
            asset=position.asset,
            order_type=OrderType.MARKET,
            price=exit_price,
            position_size=position.position_size,
            position_id=position_id,
            position=position,
        )
        exit_order.activate()
        self.orders[exit_order.id] = exit_order
        trade_manager_logger.info(
            f"Exit MARKET order created for position {position_id[:8]} at {exit_price}"
        )

    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order if it is INACTIVE or PENDING.
        """
        order = self.orders.get(order_id)
        if not order:
            trade_manager_logger.warning(
                f"Cannot cancel: Order {order_id[:8]} not found."
            )
            return False

        if order.status not in [OrderStatus.INACTIVE, OrderStatus.PENDING]:
            trade_manager_logger.warning(
                f"Cannot cancel: Order {order_id[:8]} is {order.status.value}."
            )
            return False

        order.cancel()
        self.cancelled_orders[order.id] = self.orders.pop(order.id)
        trade_manager_logger.info(f"Order {order.id[:8]} cancelled.")
        return True

    def update_order(
        self, order_id: str, new_price: float, current_price: Optional[float] = None
    ) -> bool:
        """
        Update the price of an INACTIVE or PENDING order.
        If SL > entry but < current -> convert to TRAILING.
        If TP < current -> exit immediately.
        """
        order = self.orders.get(order_id)
        if not order:
            trade_manager_logger.warning(
                f"Cannot update: Order {order_id[:8]} not found."
            )
            return False

        if order.status not in [OrderStatus.INACTIVE, OrderStatus.PENDING]:
            trade_manager_logger.warning(
                f"Cannot update: Order {order_id[:8]} is {order.status.value}."
            )
            return False

        position = order.position
        if not position or position.entry_price is None:
            trade_manager_logger.warning(
                f"Cannot update: No entry price on position {order.position_id[:8]}"
            )
            return False

        entry_price = position.entry_price

        # Handle Stop Loss logic
        if order.order_type == OrderType.STOP_LOSS:
            if new_price >= entry_price:
                if current_price is not None and new_price < current_price:
                    # Convert to trailing stop
                    old_type = order.order_type
                    old_price = order.price
                    order.order_type = (
                        OrderType.TRAILING
                    )  # You can define this in OrderType
                    order.price = new_price
                    trade_manager_logger.info(
                        f"Order {order.id[:8]}: STOP_LOSS converted to TRAILING, updated price {old_price} -> {new_price}"
                    )
                    return True
                else:
                    trade_manager_logger.warning(
                        f"Invalid SL update: new_price {new_price} not < current_price {current_price}"
                    )
                    return False

        # Handle Take Profit logic
        if order.order_type == OrderType.TAKE_PROFIT:
            if current_price is not None and new_price < current_price:
                trade_manager_logger.info(
                    f"TP order {order.id[:8]} updated below market. Executing manual exit at current price {current_price}."
                )
                self.exit_position(position.id, current_price)
                return True
            elif new_price <= entry_price:
                trade_manager_logger.warning(
                    f"Invalid TP update: new_price {new_price} <= entry_price {entry_price}"
                )
                return False

        # Valid update
        old_price = order.price
        order.price = new_price
        trade_manager_logger.info(
            f"Order {order.id[:8]} ({order.order_type.value}) price updated from {old_price} to {new_price}"
        )
        return True

    def get_position(self, position_id: str) -> Optional[Position]:
        position = self.positions.get(position_id)
        trade_manager_logger.debug(
            f"Retrieving position {position_id[:8]}: {'found' if position else 'not found'}"
        )
        return position

    def get_order(self, order_id: str) -> Optional[Order]:
        order = self.orders.get(order_id)
        trade_manager_logger.debug(
            f"Retrieving order {order_id[:8]}: {'found' if order else 'not found'}"
        )
        return order
