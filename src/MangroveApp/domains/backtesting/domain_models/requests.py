from dataclasses import dataclass
from typing import Optional, List


@dataclass
class BacktestRequest:
    """Request model for backtesting endpoint
    
    Strategies are loaded from USER_STRATEGIES_DIRECTORY environment variable.
    """
    # Market data configuration
    hourly_data_file: str  # Path to hourly CSV data file (relative or absolute)
    asset: str  # Asset symbol (e.g., "BTC")
    interval: str  # Time interval (e.g., "1HRS")
    exchange: str  # Exchange name (e.g., "coinbase")
    
    # Account configuration
    initial_balance: float
    min_balance_threshold: float
    min_trade_amount: float
    
    # Risk management configuration
    max_open_positions: int
    max_trades_per_day: int
    max_risk_per_trade: float
    max_units_per_trade: float
    max_trade_amount: float
    volatility_window: int
    target_volatility: float
    volatility_mode: str
    enable_volatility_adjustment: bool
    cooldown_bars: int
    daily_momentum_limit: float
    weekly_momentum_limit: float
    
    # Strategy configuration
    strategy_names: Optional[List[str]] = None  # List of strategy names to run (from USER_STRATEGIES_DIRECTORY)
    
    # Optional parameters
    max_hold_time_hours: Optional[int] = None
