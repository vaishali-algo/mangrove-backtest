import pandas as pd


def detect_candlestick_patterns(self, df: pd.DataFrame):
    """Detect common three-bar candlestick patterns."""
    patterns = {}

    # Ensure we have enough data (at least 3 bars)
    if len(df) < 3:
        return patterns

    # Get last three bars
    prev2 = df.iloc[-3]
    prev1 = df.iloc[-2]
    curr = df.iloc[-1]

    # Bullish Engulfing: Small red candle followed by a large green candle
    if (
        prev1["price_close"] < prev1["price_open"]
        and curr["price_close"] > curr["price_open"]
    ):
        if (
            curr["price_close"] > prev1["price_open"]
            and curr["price_open"] < prev1["price_close"]
        ):
            patterns["Bullish Engulfing"] = True

    # Bearish Engulfing: Small green candle followed by a large red candle
    if (
        prev1["price_close"] > prev1["price_open"]
        and curr["price_close"] < curr["price_open"]
    ):
        if (
            curr["price_close"] < prev1["price_open"]
            and curr["price_open"] > prev1["price_close"]
        ):
            patterns["Bearish Engulfing"] = True

    # Morning Star: Three-bar pattern (red -> small -> green) indicating reversal
    if (
        prev2["price_close"] < prev2["price_open"]
        and prev1["price_close"] > prev1["price_open"]
        and prev1["price_close"] < prev2["price_close"]
        and curr["price_close"] > prev1["price_close"]
    ):
        patterns["Morning Star"] = True

    # Evening Star: Opposite of Morning Star (green -> small -> red)
    if (
        prev2["price_close"] > prev2["price_open"]
        and prev1["price_close"] < prev1["price_open"]
        and prev1["price_close"] > prev2["price_close"]
        and curr["price_close"] < prev1["price_close"]
    ):
        patterns["Evening Star"] = True

    # Three White Soldiers: Three consecutive strong green candles
    if (
        prev2["price_close"] > prev2["price_open"]
        and prev1["price_close"] > prev1["price_open"]
        and curr["price_close"] > curr["price_open"]
        and prev1["price_close"] > prev2["price_close"]
        and curr["price_close"] > prev1["price_close"]
    ):
        patterns["Three White Soldiers"] = True

    # Three Black Crows: Three consecutive strong red candles
    if (
        prev2["price_close"] < prev2["price_open"]
        and prev1["price_close"] < prev1["price_open"]
        and curr["price_close"] < curr["price_open"]
        and prev1["price_close"] < prev2["price_close"]
        and curr["price_close"] < prev1["price_close"]
    ):
        patterns["Three Black Crows"] = True

    return patterns
