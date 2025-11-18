import pandas as pd


class MultiAssetindicators:
    """
    Manages multiple assets and timeframes.
    Calls Indicators for per-asset calculations.
    Stores historical data for real-time incremental updates.
    """

    def __init__(self, sma_periods=None, update_interval=60):
        """
        :param sma_periods: List of SMA periods to track (e.g., [20, 50, 100])
        :param update_interval: Time in seconds to update data.
        """
        self.asset_data = {}  # Store {('BTC/USD', '1H'): df, ('ETH/USD', '1D'): df}
        self.indicators = Indicators(sma_periods=sma_periods)
        self.update_interval = update_interval  # Interval in seconds

    def add_asset_data(self, asset_name: str, timeframe: str, df: pd.DataFrame):
        """Add historical price data and precompute key custom."""
        self.asset_data[(asset_name, timeframe)] = df
        self.precompute_indicators(df)

    def precompute_indicators(self, df: pd.DataFrame):
        """Precompute custom when historical data is first loaded."""
        df = self.indicators.calculate_sma(df)
        df = self.indicators.calculate_distance_from_sma(df)
        df = self.indicators.detect_sma_cross(df)
        for period in self.indicators.sma_periods:
            df = self.indicators.calculate_sma_slope(df, period)

    def update_asset_data(self, asset_name: str, timeframe: str, new_data: dict):
        """Update an asset's data and refresh only necessary custom."""
        df = self.asset_data.get((asset_name, timeframe))
        if df is not None:
            df = df.append(new_data, ignore_index=True)
            df = self.indicators.update_sma(df)
            df = self.indicators.calculate_distance_from_sma(df)
            df = self.indicators.detect_sma_cross(df)
            for period in self.indicators.sma_periods:
                df = self.indicators.calculate_sma_slope(df, period)
            self.asset_data[(asset_name, timeframe)] = df

    def precompute_indicators(self, df: pd.DataFrame):
        """Precompute custom when historical data is first loaded."""
        self.indicators.calculate_sma(df, 20)
        self.indicators.calculate_sma(df, 50)
        self.indicators.calculate_ema(df, 12)
        self.indicators.calculate_ema(df, 26)
        self.indicators.calculate_rsi(df, 14)
        self.indicators.calculate_bollinger_bands(df, 20, 2)
        self.indicators.update_vwap(df)
        self.indicators.update_obv(df)
        self.indicators.update_ad_line(df)

    def update_asset_data(self, asset_name: str, timeframe: str, new_data: dict):
        """Update an asset's data and refresh only the necessary custom."""
        df = self.asset_data.get((asset_name, timeframe))
        if df is not None:
            df = df.append(new_data, ignore_index=True)
            self.indicators.update_sma(df, 20)
            self.indicators.update_sma(df, 50)
            self.indicators.update_ema(df, 12)
            self.indicators.update_ema(df, 26)
            self.indicators.update_rsi(df, 14)
            self.indicators.update_bollinger_bands(df, 20, 2)
            self.indicators.update_vwap(df)
            self.indicators.update_obv(df)
            self.indicators.update_ad_line(df)
            self.asset_data[(asset_name, timeframe)] = df

    def analyze_asset(self, asset_name: str, timeframe: str):
        """Run full analysis for a specific asset and timeframe."""
        df = self.asset_data.get((asset_name, timeframe))
        if df is not None:
            return {
                "SMA_20": self.indicators.update_sma(df, 20),
                "SMA_50": self.indicators.update_sma(df, 50),
                "RSI": self.indicators.update_rsi(df),
                "MACD": self.indicators.update_macd(df),
                "Bollinger_Bands": self.indicators.update_bollinger_bands(df),
                "VWAP": self.indicators.update_vwap(df),
                "OBV": self.indicators.update_obv(df),
                "A/D Line": self.indicators.update_ad_line(df),
                "Candlestick_Patterns": self.indicators.detect_candlestick_patterns(df),
                "Chart_Patterns": self.indicators.detect_chart_patterns(df),
                "Anomalies": self.indicators.detect_anomalies(df),
            }
        else:
            print(f"No data found for {asset_name} ({timeframe})")
            return None

    def analyze_trade_signals(self, asset_name: str, timeframe: str):
        """Analyze trade indicators based on SMA slopes and return buy/sell indicators."""
        df = self.asset_data.get((asset_name, timeframe))
        if df is not None:
            return self.indicators.generate_trade_signal(df)
        else:
            print(f"No data found for {asset_name} ({timeframe})")
            return None

    def run_continuous_updates(self):
        """Continuously fetch new data and update metrics at the specified interval."""
        while True:
            for (asset_name, timeframe), df in self.asset_data.items():
                # Here, you'd pull the latest price data from an API (mocking for now)
                new_data = {
                    "price_close": df["price_close"].iloc[-1]
                    * 1.001  # Simulate price change
                }
                self.update_asset_data(asset_name, timeframe, new_data)
                signals = self.analyze_asset(asset_name, timeframe)
                print(f"Updated {asset_name} ({timeframe}): {signals}")

            time.sleep(self.update_interval)  # Wait for the next update cycle


def main():
    """Demonstrates how to use MultiAssetindicators with sample data."""
    sample_data = pd.DataFrame(
        {
            "price_close": [50000, 50100, 50250, 50400, 50350],
        }
    )

    indicators = MultiAssetindicators(sma_periods=[20, 50], update_interval=10)

    # Add sample asset data
    indicators.add_asset_data("BTC/USD", "1H", sample_data)

    # Run a full analysis
    full_analysis = indicators.analyze_asset("BTC/USD", "1H")
    print("Full Analysis:", full_analysis)

    # Analyze trade indicators
    trade_signals = indicators.analyze_trade_signals("BTC/USD", "1H")
    print("Trade Signals:", trade_signals)

    # Simulate continuous updates (run manually if needed)
    # custom.run_continuous_updates()


# if __name__ == "__main__":
#     main()
