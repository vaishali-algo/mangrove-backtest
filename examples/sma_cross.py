# Example implementation of an entry indicator (sma cross) and exit indicator (also sma cross).
# An entry signal and exit signal generated on the same asset form the base of a trade strategy.

import pandas as pd

# required to properly register the custom function with the trading engine
from MangroveApp.domains.indicators.registry import RuleRegistry

# must add this decorator where the registered name matches the function name
@RuleRegistry.register("sma_cross_entry")
def sma_cross_entry(df: pd.DataFrame, fast: int, slow: int, long: int = None) -> bool:
    """

    Args:
        df: timestamp, Open, High, Low, Close, Volume, trades_count, volume_traded_usd, Asset, Exchange

        fast: custom param that defines the period for the fast moving average
        slow: custom param that defines the period for the slow moving average
        long: custom param that defines the period for the long moving average

    Returns: True or False, whether or not the signal condition(s) is/are met

    """
    closes = df["Close"]
    if len(closes) < slow:
        return False
    prev_fast = closes[-fast - 1 : -1].mean()
    prev_slow = closes[-slow - 1 : -1].mean()
    curr_fast = closes[-fast:].mean()
    curr_slow = closes[-slow:].mean()
    crossed_up = prev_fast < prev_slow and curr_fast >= curr_slow
    if not crossed_up:
        return False
    if long is not None:
        if len(closes) < long:
            return False
        curr_long = closes[-long:].mean()
        if curr_fast <= curr_long or curr_slow <= curr_long:
            return False
    return True


@RuleRegistry.register("is_above_sma")
def is_above_sma(df: pd.DataFrame, period: int) -> bool:
    closes = df["Close"]
    if len(closes) < period:
        return False
    sma = closes[-period:].mean()
    if closes.iloc[-1] > sma:
        return True
    return False


@RuleRegistry.register("sma_cross_exit")
def sma_cross_exit(df: pd.DataFrame, fast: int, slow: int, long: int = None) -> bool:
    closes = df["Close"]
    if len(closes) < slow:
        return False
    prev_fast = closes[-fast - 1 : -1].mean()
    prev_slow = closes[-slow - 1 : -1].mean()
    curr_fast = closes[-fast:].mean()
    curr_slow = closes[-slow:].mean()
    crossed_down = prev_fast > prev_slow and curr_fast <= curr_slow
    if not crossed_down:
        return False
    if long is not None:
        if len(closes) < long:
            return False
        curr_long = closes[-long:].mean()
        if curr_fast >= curr_long or curr_slow >= curr_long:
            return False
    return True
