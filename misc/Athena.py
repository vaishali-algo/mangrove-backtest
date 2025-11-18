import pandas as pd


class MangroveApp:
    def __init__(self):
        pass

    # ======= Trading Intelligence =======

    def generate_trade_signal(self, df: pd.DataFrame):
        """
        Generate a simple buy/sell signal based on SMA slopes.
        If the slope of an SMA is positive, it's a buy signal.
        If it's negative, it's a sell signal.
        """
        signals = {}
        for period in self.sma_periods:
            slope_col = f"SMA_Slope_{period}"
            if slope_col in df.columns and not df[slope_col].isna().all():
                latest_slope = df[slope_col].iloc[-1]
                if latest_slope > 0:
                    signals[period] = "BUY"
                elif latest_slope < 0:
                    signals[period] = "SELL"
                else:
                    signals[period] = "HOLD"
        return signals
