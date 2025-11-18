from typing import List, Dict, Optional
from datetime import datetime

from MangroveApp.domains.managers.trade_manager import TradeManager
from MangroveApp.domains.managers.risk_manager import RiskManager
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.domains.positions.trade_record import TradeRecord
from MangroveApp.domains.positions.order import OrderType

account_logger = get_structured_logger(__name__)


class AccountManager:
    def __init__(
        self,
        initial_balance: float,
        min_balance_threshold: float = 10000.0,
        min_trade_amount: float = 1000.0,
        trade_manager: Optional[TradeManager] = None,
        risk_manager: Optional[RiskManager] = None,
    ):
        """
        AccountManager is responsible for tracking balance, positions, and interfacing
        with TradeManager and RiskManager. External RiskManager and TradeManager must
        be passed in to allow for separation of concerns.
        """
        self.cash_balance = initial_balance
        self.account_value = initial_balance

        # Configurable controls
        self.min_balance_threshold = min_balance_threshold
        self.min_trade_amount = min_trade_amount

        # External dependencies (must be provided or defaulted)
        self.trade_manager = trade_manager or TradeManager()
        self.risk_manager = risk_manager or RiskManager()

        # Internal state tracking
        self.trade_history: List[TradeRecord] = []
        self.active_positions: Dict[
            str, Dict
        ] = {}  # position_id -> {position, principal}
        self._last_open_position_ids = set()
        self._last_price_snapshot: Dict[str, float] = {}

        account_logger.debug(
            f"Initialized AccountManager: balance={self.cash_balance}, "
            f"min_balance_threshold={self.min_balance_threshold}, min_trade_amount={self.min_trade_amount}"
        )

    def step(self, current_prices: Dict[str, float]):
        self.risk_manager.step()
        self.evaluate_market(current_prices)

        current_open_position_ids = {
            pid for pid, info in self.active_positions.items() if info["position"].open
        }

        price_keys = set(current_prices.keys())
        relevant_assets = {
            info["position"].asset
            for pid, info in self.active_positions.items()
            if info["position"].open
        }

        # Check for changes in position set or relevant prices
        if (
            current_open_position_ids != self._last_open_position_ids
            or not relevant_assets.issubset(price_keys)
        ):
            # recalculate
            open_equity = 0.0
            for position_info in self.active_positions.values():
                position = position_info["position"]
                if position.open and position.entry_price is not None:
                    if position.asset not in current_prices:
                        account_logger.warning(
                            f"Missing price for asset {position.asset} during account value calculation. Check data feed."
                        )
                        continue

                    market_price = current_prices[position.asset]
                    open_equity += position.position_size * market_price

            self.account_value = self.cash_balance + open_equity

            # update cached
            self._last_open_position_ids = current_open_position_ids.copy()
            self._last_price_snapshot = current_prices.copy()
        else:
            # No change -> do nothing, keep account_value as-is
            pass

    def calculate_trade_parameters(
        self, entry_price: float, stop_loss_pct: float, reward_factor: float
    ) -> Dict:
        params = self.risk_manager.generate_trade_parameters(
            entry_price=entry_price,
            stop_loss_pct=stop_loss_pct,
            reward_factor=reward_factor,
            cash_balance=self.cash_balance,
        )

        return params

    def can_place_trade(self, asset, params: Dict) -> bool:
        stop_loss_price = params["stop_loss_price"]
        take_profit_price = params["take_profit_price"]
        entry_price = params["entry_price"]
        principal_cost = params["principal_cost"]

        if not self.risk_manager.can_place_trade(asset, params):
            return False

        if stop_loss_price >= entry_price:
            account_logger.warning("Stop loss price must be below entry price.")
            return False

        if take_profit_price <= entry_price:
            account_logger.warning("Take profit price must be above entry price.")
            return False

        if principal_cost < self.min_trade_amount:
            account_logger.warning(
                f"Principal cost {principal_cost} below minimum trade amount {self.min_trade_amount}."
            )
            return False

        if self.cash_balance - principal_cost < self.min_balance_threshold:
            account_logger.warning("Not enough cash_balance for principal cost.")
            return False

        return True

    def place_trade(
        self,
        asset: str,
        exchange: str,
        entry_price: float,
        order_type: OrderType = OrderType.LIMIT,
        params: Dict = None,
    ) -> Optional[str]:

        account_logger.debug(
            f"Trade calc: position_size={params['position_size']}, stop_loss_price={params['stop_loss_price']}, "
            f"take_profit_price={params['take_profit_price']}, total_trade_risk={params['total_trade_risk']}, "
            f"total_trade_reward={params['total_trade_reward']}, principal_cost={params['principal_cost']}, "
            f"risk_per_unit={params['risk_per_unit']}, max_risk_dollars={params['max_risk_dollars']}, "
            f"strategy={params['strategy'].name}"
        )

        self.cash_balance -= params["principal_cost"]
        self.risk_manager.on_trade_opened()

        position = self.trade_manager.create_trade(
            asset=asset,
            exchange=exchange,
            order_type=order_type,
            entry_price=entry_price,
            strategy=params["strategy"],
            position_size=params["position_size"],
            sl_price=params["stop_loss_price"],
            tp_price=params["take_profit_price"],
            max_risk_dollars=params["max_risk_dollars"],
            risk_per_unit=params["risk_per_unit"],
            reward_per_unit=params["reward_per_unit"],
            total_trade_risk=params["total_trade_risk"],
            total_trade_reward=params["total_trade_reward"],
        )

        self.active_positions[position.id] = {
            "position": position,
            "principal": params["principal_cost"],
        }
        account_logger.info(f"Placed trade: {position}")
        return position.id

    def exit_trade(self, position_id: str, exit_price: float):
        self.trade_manager.exit_position(position_id, exit_price)

    def on_position_closed(self, position) -> None:
        active = self.active_positions.get(position.id)
        if not active:
            account_logger.error(f"Unknown position id {position.id} on close.")
            return

        principal_cost = active["principal"]
        exit_price = position.value_at_close / position.position_size
        sale_proceeds = exit_price * position.position_size
        profit_loss = sale_proceeds - principal_cost

        beginning_balance = self.cash_balance
        self.cash_balance += (
            sale_proceeds  # sale proceeds includes principal + gain/loss
        )
        ending_balance = self.cash_balance

        outcome = "win" if profit_loss >= 0 else "loss"

        self.risk_manager.on_trade_closed(
            timestamp=datetime.now(),  # or bar timestamp
            asset=position.asset,
            was_loss=(profit_loss < 0.0),
        )

        trade_record = TradeRecord(
            trade_id=position.id,
            asset=position.asset,
            exchange=position.exchange,
            strategy=position.strategy,
            entry_price=position.entry_price,
            exit_price=exit_price,
            position_size=position.position_size,
            outcome=outcome,
            profit_loss=profit_loss,
            beginning_balance=beginning_balance,
            ending_balance=ending_balance,
            created_timestamp=position.created_at,
            entry_timestamp=position.entry_timestamp,
            exit_timestamp=position.exit_timestamp,
        )
        self.trade_history.append(trade_record)
        self.active_positions[position.id]["logged"] = True
        self.trade_manager.closed_positions[
            position.id
        ] = self.trade_manager.positions.pop(position.id)

        for ord in position.orders:
            if ord in self.trade_manager.orders:
                self.trade_manager.cancelled_orders[
                    ord.id
                ] = self.trade_manager.orders.pop(ord.id)

        # Cleanup
        del self.active_positions[position.id]

        # account_logger.info(f"Position closed: {position.id}, PnL={profit_loss}, new_balance={ending_balance}, outcome={outcome}")
        account_logger.info(f"position closed: {trade_record}")

    def evaluate_market(self, current_prices: Dict[str, float]):
        self.current_prices = current_prices
        if self.cash_balance < self.min_balance_threshold:
            return

        for asset, price in current_prices.items():
            self.trade_manager.evaluate_orders(current_prices={asset: price})

        closed_positions = [
            pid
            for pid, info in self.active_positions.items()
            if not info["position"].open and info["position"].value_at_close is not None
        ]
        for pid in closed_positions:
            position = self.active_positions[pid]["position"]
            self.on_position_closed(position)

    def get_performance_metrics(self) -> Dict:
        if not self.trade_history:
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "total_pnl": 0.0,
                "current_balance": self.cash_balance,
            }

        total_trades = len(self.trade_history)
        wins = sum(1 for trade in self.trade_history if trade.outcome == "win")
        total_pnl = sum(trade.profit_loss for trade in self.trade_history)

        return {
            "total_trades": total_trades,
            "win_rate": wins / total_trades,
            "total_pnl": total_pnl,
            "current_balance": self.cash_balance,
        }

    def force_close_all_at_entry(self):
        for pid, info in list(self.active_positions.items()):
            position = info["position"]
            if position.open:
                exit_price = position.entry_price
                orders_to_cancel = position.close(exit_price)
                self.on_position_closed(position)
                for cancelled_order in orders_to_cancel:
                    self.trade_manager.cancel_order(cancelled_order.id)
