from datetime import datetime, timedelta
from collections import defaultdict, deque
from typing import Dict

from MangroveApp.utils.structured_logger import get_structured_logger

risk_manager_logger = get_structured_logger(__name__)


class RiskManager:
    def __init__(
        self,
        max_open_positions=100,
        max_trades_per_day=100,
        max_risk_per_trade=0.01,
        max_units_per_trade=1,
        max_trade_amount=100000,
        volatility_window=24,
        target_volatility=0.02,
        volatility_mode="stddev",
        enable_volatility_adjustment=False,
        max_hold_time_hours=None,
        cooldown_bars=24,
        daily_momentum_limit=3,
        weekly_momentum_limit=6,
    ):

        self.max_open_positions = max_open_positions
        self.max_trades_per_day = max_trades_per_day
        self.max_risk_per_trade = max_risk_per_trade
        self.max_units_per_trade = max_units_per_trade
        self.max_trade_amount = max_trade_amount
        self.volatility_window = volatility_window
        self.target_volatility = target_volatility
        self.volatility_mode = volatility_mode
        self.enable_volatility_adjustment = enable_volatility_adjustment
        self.max_hold_time_hours = max_hold_time_hours
        self.cooldown_bars = cooldown_bars

        self.daily_momentum_limit = daily_momentum_limit
        self.weekly_momentum_limit = weekly_momentum_limit

        self.open_position_count = 0
        self.daily_trade_counter = {}
        self.today = None
        self.cooldown_remaining = defaultdict(int)

        # New: rolling win/loss trackers
        self.track_daily = defaultdict(lambda: deque([0] * 24, maxlen=24))
        self.track_weekly = defaultdict(lambda: deque([0] * 168, maxlen=168))

    def reset_daily_trades(self, timestamp):
        """
        Resets the daily trade counter if new day detected.
        """
        if self.today != timestamp.date():
            self.today = timestamp.date()
            self.daily_trade_counter[self.today] = 0

    def register_trade(self, timestamp):
        """
        Increments daily trade count.
        """
        self.reset_daily_trades(timestamp)
        self.daily_trade_counter[self.today] += 1

    def current_daily_trade_count(self):
        return self.daily_trade_counter.get(self.today, 0)

    def step(self):
        for asset in self.cooldown_remaining:
            if self.cooldown_remaining[asset] > 0:
                self.cooldown_remaining[asset] -= 1

    def start_cooldown(self, asset: str, bars: int = None):
        """
        Starts a cooldown for the given asset. If bars not specified, use default cooldown.
        """
        self.cooldown_remaining[asset] = (
            bars if bars is not None else self.cooldown_bars
        )

    def can_place_trade(self, asset, params: Dict) -> bool:
        if self.open_position_count >= self.max_open_positions:
            return False
        if self.cooldown_remaining.get(asset, 0) > 0:
            return False
        if self.current_daily_trade_count() >= self.max_trades_per_day:
            return False
        return True

    def can_place_trade_needtofix(self, asset, timestamp, window_df):
        """
        Risk gate for trade entry.

        Returns:
            allow (bool)
            size_multiplier (float)
            stop_loss_pct (Optional[float])
            take_profit_pct (Optional[float])
        """
        self.reset_daily_trades(timestamp)

        if self.cooldown_remaining.get(asset, 0) > 0:
            return False, 1.0, None, None

        if self.open_position_count >= self.max_open_positions:
            return False, 1.0, None, None

        if self.current_daily_trade_count() >= self.max_trades_per_day:
            return False, 1.0, None, None

        # if self.enable_volatility_adjustment and len(window_df) >= self.volatility_window:
        #     returns = window_df["Close"].pct_change().dropna()
        #     recent_vol = returns[-self.volatility_window:].std()
        #
        #     if recent_vol == 0:
        #         recent_vol = 1e-8
        #
        #     size_multiplier = self.target_volatility / recent_vol
        #     sl_tp_multiplier = min(max(recent_vol / self.target_volatility, 0.5), 2.0)
        #
        #     return True, size_multiplier, sl_tp_multiplier, sl_tp_multiplier

        return True, 1.0, None, None

    def should_force_exit(self, position, current_price, current_bar_index):
        """
        Determines if a position must be exited due to risk constraints.
        - Check max loss
        - Check max holding duration
        """
        if not position.open:
            return False

        # Check max holding time
        if self.max_hold_time_hours is not None:
            bars_held = current_bar_index - position.entry_bar_index
            if bars_held >= self.max_hold_time_hours:
                return True

        return False

    def on_trade_opened(self):
        self.open_position_count += 1

    def on_trade_closed(self, timestamp, asset, was_loss):
        self.open_position_count = max(0, self.open_position_count - 1)
        self.register_trade(timestamp)

        # Track result (+1 for win, -1 for loss)
        result = -1 if was_loss else 1
        self.track_daily[asset].append(result)
        self.track_weekly[asset].append(result)

        if was_loss:
            daily_sum = sum(self.track_daily[asset])
            weekly_sum = sum(self.track_weekly[asset])

            if self.cooldown_bars is not None:
                if daily_sum >= self.daily_momentum_limit:
                    self.start_cooldown(asset, self.cooldown_bars)
                    self.track_daily[asset] = deque([0] * 24, maxlen=24)

                if weekly_sum >= self.weekly_momentum_limit:
                    self.start_cooldown(asset, self.cooldown_bars * 3)
                    self.track_weekly[asset] = deque([0] * 168, maxlen=168)

    def generate_trade_parameters(
        self,
        entry_price: float,
        stop_loss_pct: float,
        reward_factor: float,
        cash_balance: float,
    ) -> Dict:
        max_risk_dollars = cash_balance * self.max_risk_per_trade
        risk_per_unit = entry_price * stop_loss_pct
        if risk_per_unit <= 0:
            raise ValueError("Stop loss pct or entry price invalid")

        position_size = round(max_risk_dollars / risk_per_unit, 8)

        if self.max_units_per_trade is not None:
            if position_size > self.max_units_per_trade:
                position_size = self.max_units_per_trade

        principal_cost = entry_price * position_size

        if principal_cost > self.max_trade_amount:
            position_size = round(self.max_trade_amount / entry_price, 8)
            principal_cost = entry_price * position_size

        stop_loss_price = entry_price - risk_per_unit
        reward_per_unit = risk_per_unit * reward_factor
        take_profit_price = entry_price + reward_per_unit
        total_trade_risk = risk_per_unit * position_size
        total_trade_reward = reward_per_unit * position_size

        return {
            "position_size": position_size,
            "stop_loss_price": stop_loss_price,
            "take_profit_price": take_profit_price,
            "principal_cost": principal_cost,
            "total_trade_risk": total_trade_risk,
            "total_trade_reward": total_trade_reward,
            "max_risk_dollars": max_risk_dollars,
            "risk_per_unit": risk_per_unit,
            "reward_per_unit": reward_per_unit,
        }
