import pandas as pd

# required to properly register the custom function with the trading engine
from MangroveApp.domains.indicators.registry import RuleRegistry
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)


@RuleRegistry.register("is_above_sma")
def is_above_sma(df: pd.DataFrame, period: int) -> bool:
    """
    Check if the current price is above the Simple Moving Average.
    
    Calculates the SMA for the given period and returns True if the most recent
    close price is strictly greater than the SMA value. Returns False if insufficient
    data is available.
    
    Args:
        df: DataFrame with OHLCV data, must include "Close" column
        period: SMA period in bars (e.g., 20, 50, 200)
        
    Returns:
        True if close > SMA, False otherwise
    """
    closes = df["Close"]
    if len(closes) < period:
        return False
    sma = closes[-period:].mean()
    return closes.iloc[-1] > sma


@RuleRegistry.register("sma_cross_entry")
def sma_cross_entry(df: pd.DataFrame, fast: int, slow: int) -> bool:
    """
    Detect a bullish SMA crossover as an entry signal.
    
    Returns True when the fast SMA crosses above the slow SMA (golden cross).
    This is a momentum-driven entry signal, indicating a transition from
    bearish to bullish momentum.
    
    The crossover detection compares the previous and current bars:
    - Previous bar: fast SMA <= slow SMA (convergence/bearish)
    - Current bar: fast SMA > slow SMA (crossover/bullish)
    
    Args:
        df: DataFrame with OHLCV data, must include "Close" column
        fast: Fast SMA period in bars (e.g., 10, 18, 50) - must be < slow
        slow: Slow SMA period in bars (e.g., 20, 48, 200) - must be > fast
        
    Returns:
        True if bullish crossover detected in the current bar, False otherwise
    """
    closes = df["Close"]
    if len(closes) < slow:
        return False
    
    # Calculate SMAs
    fast_sma = closes.rolling(window=fast).mean()
    slow_sma = closes.rolling(window=slow).mean()
    
    # Check if we have enough data for the crossover (need 2 bars to detect crossing)
    if len(fast_sma) < 2 or len(slow_sma) < 2:
        return False
    
    # Check for bullish crossover (fast SMA crosses above slow SMA)
    current_fast = fast_sma.iloc[-1]
    current_slow = slow_sma.iloc[-1]
    prev_fast = fast_sma.iloc[-2]
    prev_slow = slow_sma.iloc[-2]
    
    # Bullish crossover: fast was below or equal to slow, now fast is above slow
    return prev_fast <= prev_slow and current_fast > current_slow


@RuleRegistry.register("sma_cross_exit")
def sma_cross_exit(df: pd.DataFrame, fast: int, slow: int) -> bool:
    """
    Detect a bearish SMA crossover as an exit signal.
    
    Returns True when the fast SMA crosses below the slow SMA (death cross).
    This is a momentum-driven exit signal, indicating a transition from
    bullish to bearish momentum.
    
    The crossover detection compares the previous and current bars:
    - Previous bar: fast SMA >= slow SMA (momentum/bullish)
    - Current bar: fast SMA < slow SMA (crossover/bearish)
    
    Args:
        df: DataFrame with OHLCV data, must include "Close" column
        fast: Fast SMA period in bars (e.g., 10, 18, 50) - must be < slow
        slow: Slow SMA period in bars (e.g., 20, 48, 200) - must be > fast
        
    Returns:
        True if bearish crossover detected in the current bar, False otherwise
    """
    closes = df["Close"]
    if len(closes) < slow:
        return False
    
    # Calculate SMAs
    fast_sma = closes.rolling(window=fast).mean()
    slow_sma = closes.rolling(window=slow).mean()
    
    # Check if we have enough data for the crossover (need 2 bars to detect crossing)
    if len(fast_sma) < 2 or len(slow_sma) < 2:
        return False
    
    # Check for bearish crossover (fast SMA crosses below slow SMA)
    current_fast = fast_sma.iloc[-1]
    current_slow = slow_sma.iloc[-1]
    prev_fast = fast_sma.iloc[-2]
    prev_slow = slow_sma.iloc[-2]
    
    # Bearish crossover: fast was above or equal to slow, now fast is below slow
    return prev_fast >= prev_slow and current_fast < current_slow
