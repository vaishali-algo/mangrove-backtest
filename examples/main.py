import os
import json
import importlib.util
import re
import sys
from pprint import pprint
from dotenv import load_dotenv
from MangroveApp.metrics import Metrics
from MangroveApp.domains.managers.risk_manager import RiskManager
from MangroveApp.domains.managers.account_manager import AccountManager
from MangroveApp.domains.managers.trade_manager import TradeManager
from MangroveApp.domains.backtesting.services import SimulationRunner
from MangroveApp.utils.utils import Utils
from MangroveApp.utils.market_data_loader import MarketDataLoaderRolling
from MangroveApp.domains.strategies.strategy import Strategy
from MangroveApp.domains.strategies.strategy_loader import *
from MangroveApp.domains.managers.trading_system import TradingSystem
from MangroveApp.domains.indicators.signals import *
from MangroveApp.utils.structured_logger import setup_structured_logging


if __name__ == "__main__":
    load_dotenv(override=True)
    # Set up MangroveApp logging only
    logger = setup_structured_logging("MangroveApp", environment=os.getenv("ENVIRONMENT", "dev"))
    logger.info("Starting MangroveApp")
    
    strategies_dir = os.getenv("USER_STRATEGIES_DIRECTORY")
    print("USER_STRATEGIES_DIRECTORY =", strategies_dir)
    if not os.path.isdir(strategies_dir):
        raise FileNotFoundError(f"Strategy directory does not exist: {strategies_dir}")

    if "~" in strategies_dir:
        strategies_dir = os.path.expanduser(strategies_dir)
    strategies = {}

    for fname in os.listdir(strategies_dir):
        if fname.endswith(".json"):
            base = os.path.splitext(fname)[0]
            with open(os.path.join(strategies_dir, fname), "r") as f:
                result = json.load(f)
                strategies[result["name"]] = Strategy(config=result)
                load_sidecar_module(strategies_dir, base)

    params = {
        # btc_hourly_data_file is only for testing
        "btc_hourly_data_file": "btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
        "btc_daily_data_file": "btc_coinbase_2020-01-01-00_2025-04-26-23_1D.csv",
        # user selects the asset and the timeframe the strategy works on
        "asset": "btc",
        "interval": "1HRS",
        # user can select exchange, or the system will automatically find the best one
        "exchange": "coinbase",
        # ------ account management -------
        # comes from connected wallet or user specifies a lower amount
        "initial_balance": 1000000,
        "min_balance_threshold": 0.1,
        "min_trade_amount": 1000,
        "max_open_positions": 1000,
        "max_trades_per_day": 10000,
        "max_risk_per_trade": 0.01,
        "max_units_per_trade": 100000,
        "max_trade_amount": 100000,
        "volatility_window": 24,
        "target_volatility": 0.02,
        "volatility_mode": "stddev",
        "enable_volatility_adjustment": False,
        "max_hold_time_hours": None,
        "cooldown_bars": 24,
        "daily_momentum_limit": 3,
        "weekly_momentum_limit": 3,
    }

    df_btc_hourly = Utils.load_df(params["btc_hourly_data_file"])
    df_btc_hourly.drop(columns=["Unnamed: 0", "time_period_end"], inplace=True)
    df_btc_hourly.rename(
        columns={
            "time_period_start": "timestamp",
            "price_open": "Open",
            "price_high": "High",
            "price_low": "Low",
            "price_close": "Close",
            "volume_traded": "Volume",
        },
        inplace=True,
    )
    df_btc_hourly["Asset"] = params["asset"].upper()
    df_btc_hourly["Exchange"] = params["exchange"].upper()

    df_btc_daily = Utils.load_df(params["btc_hourly_data_file"])
    try:
        df_btc_daily.drop(columns=["Unnamed: 0", "time_period_end"], inplace=True)
    except KeyError:
        pass
    df_btc_daily.rename(
        columns={
            "time_period_start": "timestamp",
            "price_open": "Open",
            "price_high": "High",
            "price_low": "Low",
            "price_close": "Close",
            "volume_traded": "Volume",
        },
        inplace=True,
    )
    df_btc_daily["Asset"] = params["asset"].upper()
    df_btc_daily["Exchange"] = params["exchange"].upper()

    risk_manager = RiskManager(
        max_open_positions=params["max_open_positions"],
        max_trades_per_day=params["max_trades_per_day"],
        max_risk_per_trade=params["max_risk_per_trade"],
        max_units_per_trade=params["max_units_per_trade"],
        max_trade_amount=params["max_trade_amount"],
        volatility_window=params["volatility_window"],
        target_volatility=params["target_volatility"],
        volatility_mode=params["volatility_mode"],
        enable_volatility_adjustment=params["enable_volatility_adjustment"],
        max_hold_time_hours=params["max_hold_time_hours"],
        cooldown_bars=params["cooldown_bars"],
        daily_momentum_limit=params["daily_momentum_limit"],
        weekly_momentum_limit=params["weekly_momentum_limit"],
    )

    trade_manager = TradeManager()
    account_manager = AccountManager(
        initial_balance=params["initial_balance"],
        min_balance_threshold=params["min_balance_threshold"],
        min_trade_amount=params["min_trade_amount"],
        risk_manager=risk_manager,
        trade_manager=trade_manager,
    )

    # no longer works with multi-indicator / multi timframe support
    # lookback = max(params["strategies"]["simple"]['entry']['params'].values()) + 1
    lookback = 100

    loader_btc_hourly = MarketDataLoaderRolling(
        df_btc_hourly[41000:], frequency="1H", window_size=lookback
    )

    loader_btc_daily = MarketDataLoaderRolling(
        df_btc_daily[41000:], frequency="1D", window_size=lookback
    )

    trading_system = TradingSystem(
        strategies=strategies,
        risk_manager=risk_manager,
        trade_manager=trade_manager,
        account_manager=account_manager,
    )

    runner = SimulationRunner(
        loaders={"1HR": loader_btc_hourly, "1D": loader_btc_daily},
        trading_system=trading_system,
    )

    daily_balances, daily_returns, hourly_balances, daily_values = runner.run()

    res = Metrics.compute_metrics(
        trade_history=account_manager.trade_history,
        daily_returns=daily_returns,
        daily_balances=daily_balances,
        starting_balance=params["initial_balance"],
        ending_balance=account_manager.account_value,
    )

    pprint(res)
    logger.info("MangroveApp run completed")
    # plot_trading_results(daily_balances, daily_returns, daily_values)
