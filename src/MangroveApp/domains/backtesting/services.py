import os
import json
import time
from typing import Dict, Any, Optional
from collections import defaultdict
import pandas as pd
from datetime import timedelta, datetime

from MangroveApp.domains.backtesting.domain_models import BacktestRequest, BacktestResult
from MangroveApp.domains.strategies.strategy import Strategy
from MangroveApp.domains.strategies.strategy_loader import load_sidecar_module
from MangroveApp.domains.managers.risk_manager import RiskManager
from MangroveApp.domains.managers.account_manager import AccountManager
from MangroveApp.domains.managers.trade_manager import TradeManager
from MangroveApp.domains.managers.trading_system import TradingSystem
from MangroveApp.utils.utils import Utils
from MangroveApp.utils.market_data_loader import MarketDataLoaderRolling
from MangroveApp.metrics import Metrics
from MangroveApp.domains.indicators.signals import *
from MangroveApp.domains.positions.order import OrderType
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)

min_hold_time = timedelta(minutes=10)


class SimulationRunner:
    """Internal helper: Runs the backtest simulation using market data and trading system"""
    
    def __init__(self, loaders: Dict[str, Any], trading_system):
        self.loaders = loaders  # { "1HR": MarketDataLoaderRolling, "1D": MarketDataLoaderRolling }
        self.trading_system = trading_system

        # Determine the highest-frequency loader (smallest timedelta)
        self.sorted_timeframes = sorted(loaders.keys(), key=lambda tf: pd.Timedelta(tf))
        self.primary_tf = self.sorted_timeframes[0]
        self.primary_loader = self.loaders[self.primary_tf]

        self.num_ticks = 0
        self.hourly_balances = []
        self.daily_balances = []
        self.daily_returns = []
        self.daily_values = []

        self.latest_bars = {}  # { "1HR": bar_dict, "1D": bar_dict }
        self.windows = {}  # { "1HR": window_df, "1D": window_df }

    def run(self):
        """Execute the simulation, returning balance and return data"""
        for primary_window, primary_bar in self.primary_loader:
            self.num_ticks += 1

            # Update latest for primary timeframe
            self.latest_bars[self.primary_tf] = primary_bar
            self.windows[self.primary_tf] = primary_window

            # Step other loaders only when needed
            for tf in self.sorted_timeframes[1:]:
                loader = self.loaders[tf]
                expected_interval = pd.Timedelta(tf)
                base_interval = pd.Timedelta(self.primary_tf)
                step_ratio = int(expected_interval / base_interval)

                # Step the loader only every N base ticks
                if self.num_ticks % step_ratio == 0:
                    try:
                        window, bar = next(loader)
                        self.latest_bars[tf] = bar
                        self.windows[tf] = window
                    except StopIteration:
                        pass  # No more data for this tf

            # Skip if any required timeframe is missing data
            if not all(
                tf in self.windows for tf in self.trading_system.required_timeframes
            ):
                continue

            # Run logic
            current_price = self.latest_bars[self.primary_tf]["Close"]
            bar = self.latest_bars[self.primary_tf]

            current_balance = self.trading_system.account_manager.cash_balance
            self.hourly_balances.append(current_balance)

            for strategy in self.trading_system.strategies.values():

                if strategy.generate_entry_signal(self.windows):
                    params = (
                        self.trading_system.account_manager.calculate_trade_parameters(
                            current_price,
                            strategy.stop_loss_pct,
                            strategy.reward_factor,
                        )
                    )
                    params["entry_price"] = current_price
                    params["strategy"] = strategy

                    if self.trading_system.account_manager.can_place_trade(
                        bar["Asset"], params
                    ):
                        trade_id = self.trading_system.account_manager.place_trade(
                            asset=bar["Asset"],
                            exchange=bar["Exchange"],
                            entry_price=current_price,
                            order_type=OrderType.LIMIT,
                            params=params,
                        )
                        if trade_id:
                            logger.info(f"Entering position {trade_id[:8]}")

            for (
                pos_info
            ) in self.trading_system.account_manager.active_positions.values():
                pos = pos_info["position"]
                strategy = pos.strategy

                if not pos.open or pos.asset.upper() != bar["Asset"].upper():
                    continue

                if datetime.now() - pos.entry_timestamp < min_hold_time:
                    continue

                if strategy.generate_exit_signal(pos, self.windows):
                    logger.info(f"Exit signal triggered for position {pos.id}")
                    self.trading_system.account_manager.exit_trade(
                        pos.id, current_price
                    )
                    continue

                if self.trading_system.account_manager.risk_manager.should_force_exit(
                    pos, current_price, self.num_ticks
                ):
                    logger.info(f"Force exit triggered for {pos.id}")
                    self.trading_system.account_manager.exit_trade(
                        pos.id, current_price
                    )

            self.trading_system.account_manager.step({bar["Asset"]: current_price})

            if self.num_ticks % 24 == 0:
                self.daily_balances.append(current_balance)
                self.daily_values.append(
                    self.trading_system.account_manager.account_value
                )

                if len(self.daily_values) > 1:
                    prev_val = self.daily_values[-2]
                    ret = (
                        self.trading_system.account_manager.account_value - prev_val
                    ) / prev_val
                else:
                    ret = 0.0

                self.daily_returns.append(ret)

        self.trading_system.account_manager.force_close_all_at_entry()
        return (
            self.daily_balances,
            self.daily_returns,
            self.hourly_balances,
            self.daily_values,
        )


# ============================================================================
# SERVICE FUNCTIONS (Flask-RESTX compatible, function-based pattern)
# ============================================================================

def run_backtest(request: BacktestRequest, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Run a backtest with the given request and user context.
    
    Strategies are loaded from USER_STRATEGIES_DIRECTORY environment variable.
    Only specified strategy_names are run (or all if not specified).
    
    Args:
        request: BacktestRequest containing configuration
        user_context: User-specific context (optional)
        
    Returns:
        Dictionary with backtest results (success, metrics, execution_time_seconds, etc)
    """
    start_time = time.time()
    
    try:
        logger.info(f"Starting backtest for asset {request.asset}")
        
        # Load strategies from USER_STRATEGIES_DIRECTORY
        strategies = _load_strategies(request)
        
        if not strategies:
            logger.warning("No strategies loaded for backtest")
            return {
                "success": False,
                "metrics": {},
                "error": "No strategies loaded",
                "execution_time_seconds": time.time() - start_time
            }
        
        logger.info(f"Loaded {len(strategies)} strategies: {list(strategies.keys())}")
        
        # Load and preprocess market data
        data_loaders = _prepare_data_loaders(request)
        logger.info(f"Prepared {len(data_loaders)} data loaders")
        
        # Initialize managers
        managers = _initialize_managers(request)
        logger.info("Managers initialized")
        
        # Initialize trading system
        trading_system = TradingSystem(
            strategies=strategies,
            risk_manager=managers["risk_manager"],
            trade_manager=managers["trade_manager"],
            account_manager=managers["account_manager"],
        )
        
        logger.info(f"Trading system initialized with {len(trading_system.strategies)} strategies")
        
        # Run backtest using SimulationRunner
        runner = SimulationRunner(
            loaders=data_loaders,
            trading_system=trading_system,
        )
        
        logger.info("Starting simulation...")
        daily_balances, daily_returns, hourly_balances, daily_values = runner.run()
        logger.info("Simulation completed")
        
        # Compute metrics
        metrics = Metrics.compute_metrics(
            trade_history=managers["account_manager"].trade_history,
            daily_returns=daily_returns,
            daily_balances=daily_balances,
            starting_balance=request.initial_balance,
            ending_balance=managers["account_manager"].account_value,
        )
        
        execution_time = time.time() - start_time
        logger.info(f"Backtest completed successfully in {execution_time:.2f}s with {len(managers['account_manager'].trade_history)} trades")
        
        return {
            "success": True,
            "metrics": metrics,
            "execution_time_seconds": execution_time,
            "trade_count": len(managers["account_manager"].trade_history),
            "strategy_names": list(strategies.keys())
        }
        
    except Exception as e:
        execution_time = time.time() - start_time
        logger.error(f"Backtest failed: {e}", exc_info=True)
        return {
            "success": False,
            "metrics": {},
            "error": str(e),
            "execution_time_seconds": execution_time
        }


# ============================================================================
# INTERNAL HELPER FUNCTIONS
# ============================================================================

def _load_strategies(request: BacktestRequest) -> Dict[str, Strategy]:
    """Load strategies from USER_STRATEGIES_DIRECTORY"""
    strategies_dir = os.getenv("USER_STRATEGIES_DIRECTORY")
    
    if not strategies_dir:
        raise ValueError("USER_STRATEGIES_DIRECTORY environment variable is not set")
    
    if "~" in strategies_dir:
        strategies_dir = os.path.expanduser(strategies_dir)
    
    if not os.path.isdir(strategies_dir):
        raise FileNotFoundError(f"Strategy directory does not exist: {strategies_dir}")
    
    strategies = {}
    
    for fname in os.listdir(strategies_dir):
        if fname.endswith(".json"):
            strategy_name = os.path.splitext(fname)[0]
            
            # Skip if specific strategy_names were requested and this isn't one of them
            if request.strategy_names and strategy_name not in request.strategy_names:
                logger.debug(f"Skipping strategy {strategy_name} (not in requested list)")
                continue
            
            try:
                with open(os.path.join(strategies_dir, fname), "r") as f:
                    config = json.load(f)
                    strategies[config["name"]] = Strategy(config=config)
                    load_sidecar_module(strategies_dir, strategy_name)
                logger.debug(f"Loaded strategy: {config['name']}")
            except Exception as e:
                logger.warning(f"Failed to load strategy {strategy_name}: {e}")
    
    return strategies


def _prepare_data_loaders(request: BacktestRequest) -> Dict[str, Any]:
    """Prepare market data loaders (hourly and daily from hourly data)"""
    data_loaders = {}
    lookback = 100
    
    # Load hourly data
    df_hourly = Utils.load_df(request.hourly_data_file)
    df_hourly = _preprocess_dataframe(df_hourly, request.asset, request.exchange)
    data_loaders["1HR"] = MarketDataLoaderRolling(
        df_hourly[41000:], frequency="1H", window_size=lookback
    )
    
    # Create daily loader from hourly data (same approach as main.py)
    df_daily = df_hourly.copy()
    data_loaders["1D"] = MarketDataLoaderRolling(
        df_daily[41000:], frequency="1D", window_size=lookback
    )
    
    return data_loaders


def _preprocess_dataframe(df, asset: str, exchange: str):
    """Preprocess market data dataframe"""
    # Drop unnecessary columns
    columns_to_drop = ["Unnamed: 0", "time_period_end"]
    for col in columns_to_drop:
        if col in df.columns:
            df.drop(columns=[col], inplace=True)
    
    # Rename columns to standard format
    column_mapping = {
        "time_period_start": "timestamp",
        "price_open": "Open",
        "price_high": "High",
        "price_low": "Low",
        "price_close": "Close",
        "volume_traded": "Volume",
    }
    df.rename(columns=column_mapping, inplace=True)
    
    # Add asset and exchange information
    df["Asset"] = asset.upper()
    df["Exchange"] = exchange.upper()
    
    return df


def _initialize_managers(request: BacktestRequest) -> Dict[str, Any]:
    """Initialize risk, trade, and account managers"""
    risk_manager = RiskManager(
        max_open_positions=request.max_open_positions,
        max_trades_per_day=request.max_trades_per_day,
        max_risk_per_trade=request.max_risk_per_trade,
        max_units_per_trade=request.max_units_per_trade,
        max_trade_amount=request.max_trade_amount,
        volatility_window=request.volatility_window,
        target_volatility=request.target_volatility,
        volatility_mode=request.volatility_mode,
        enable_volatility_adjustment=request.enable_volatility_adjustment,
        max_hold_time_hours=request.max_hold_time_hours,
        cooldown_bars=request.cooldown_bars,
        daily_momentum_limit=request.daily_momentum_limit,
        weekly_momentum_limit=request.weekly_momentum_limit,
    )
    
    trade_manager = TradeManager()
    
    account_manager = AccountManager(
        initial_balance=request.initial_balance,
        min_balance_threshold=request.min_balance_threshold,
        min_trade_amount=request.min_trade_amount,
        risk_manager=risk_manager,
        trade_manager=trade_manager,
    )
    
    return {
        "risk_manager": risk_manager,
        "trade_manager": trade_manager,
        "account_manager": account_manager,
    }
