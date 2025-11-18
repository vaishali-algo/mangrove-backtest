from collections import deque, defaultdict
import pandas as pd
import time


def normalize_timeframe(tf: str) -> str:
    tf = tf.upper()
    tf = tf.replace("MINS", "MIN").replace("MIN", "min")
    tf = tf.replace("HRS", "H").replace("HR", "H")
    tf = tf.replace("DAYS", "D").replace("DAY", "D")
    tf = tf.replace("WEEKS", "W").replace("WEEK", "W")
    return tf


class MarketDataLoaderRolling:
    def __init__(self, source, frequency="1HR", window_size=100, assets=None):
        self.df = source.sort_values("timestamp").reset_index(drop=True)
        self.frequency = frequency
        self.window_size = window_size
        self.index = 1  # start at second row so we can form window
        self.assets = assets

    def __iter__(self):
        return self

    def __next__(self):
        if self.index >= len(self.df):
            raise StopIteration

        start = max(0, self.index - self.window_size)
        window = self.df.iloc[start : self.index]
        current = self.df.iloc[self.index]

        self.index += 1
        return window, current


class MultiTimeframeLoaderRolling:
    def __init__(
        self, df, base_freq="1H", timeframes=None, window_sizes=None, assets=None
    ):
        self.df = df.copy().sort_values("timestamp").reset_index(drop=True)
        self.df["timestamp"] = pd.to_datetime(self.df["timestamp"])
        self.base_freq = pd.Timedelta(normalize_timeframe(base_freq))

        self.timeframes = timeframes or [base_freq]
        self.timeframes = [normalize_timeframe(tf) for tf in self.timeframes]
        self.window_sizes = window_sizes or {tf: 100 for tf in self.timeframes}
        self.assets = set(assets) if assets else None

        self.index = 1
        self.windows = defaultdict(lambda: deque(maxlen=100))
        self.raw_buffer = []

        self.tick_counters = {}
        for tf in self.timeframes:
            ratio = int(pd.Timedelta(tf) / self.base_freq)
            self.tick_counters[tf] = {"counter": 0, "trigger": ratio}

    def __iter__(self):
        return self

    def __next__(self):
        if self.index >= len(self.df):
            raise StopIteration

        row = self.df.iloc[self.index]
        self.raw_buffer.append(row)
        self.index += 1

        row_asset = row["Asset"]
        if self.assets and row_asset not in self.assets:
            return self.__next__()  # Skip irrelevant assets

        output = {}

        buffer_df = pd.DataFrame(self.raw_buffer)
        buffer_df["timestamp"] = pd.to_datetime(buffer_df["timestamp"])
        buffer_df = buffer_df.set_index("timestamp")

        # Always return latest window for base_freq
        base_tf = str(self.base_freq)
        base_key = (row_asset, base_tf)
        base_rows = self.df.iloc[
            max(0, self.index - self.window_sizes.get(base_tf, 100)) : self.index
        ]
        self.windows[base_key].extend(base_rows.to_dict("records"))
        output[base_key] = (pd.DataFrame(self.windows[base_key]), row.to_dict())

        # Update other timeframes
        for tf, meta in self.tick_counters.items():
            if tf == base_tf:
                continue
            meta["counter"] += 1
            if meta["counter"] >= meta["trigger"]:
                meta["counter"] = 0
                resampled = (
                    buffer_df[buffer_df["Asset"] == row_asset]
                    .resample(tf)
                    .agg(
                        {
                            "Open": "first",
                            "High": "max",
                            "Low": "min",
                            "Close": "last",
                            "Volume": "sum",
                            "Asset": "first",
                            "Exchange": "first",
                        }
                    )
                    .dropna()
                )

                if len(resampled) >= 1:
                    current_bar = resampled.iloc[-1].to_dict()
                    tf_key = (row_asset, tf)
                    self.windows[tf_key].append(current_bar)
                    output[tf_key] = (pd.DataFrame(self.windows[tf_key]), current_bar)

        return output


# class MarketDataLoader:
#     def __init__(self, source, frequency, window_size=100, assets=['BTC'], exchange='coinbase'):
#         self.source = source
#         self.frequency = frequency
#         self.window_size = window_size
#         self.assets = assets  # optional filter

#         self.is_historical = isinstance(source, pd.DataFrame)
#         self.index = 0  # for historical mode
#         self.exchange = exchange

#         self.windows = {}  # (exchange, asset) -> deque of bars

#         if self.is_historical:
#             self.df = source
#             if "timestamp" not in self.df.columns:
#                 raise ValueError("Historical data must include 'timestamp' column")
#             self.df = self.df.sort_values("timestamp")  # ensure chronological order
#             if self.assets:
#                 self.df = self.df[self.df["Asset"].isin(self.assets)]
#             self.total_steps = self.df["timestamp"].nunique()
#             self.timestamps = self.df["timestamp"].unique()
#         else:
#             self.api_client = source

#     def __iter__(self):
#         return self

#     def __next__(self):
#         if self.is_historical:
#             if self.index >= len(self.timestamps):
#                 raise StopIteration

#             ts = self.timestamps[self.index]
#             # Use groupby or direct indexing instead of filtering
#             df_slice = self.df[self.df["timestamp"] == ts].set_index(["Exchange", "Asset"])

#             bar_bundle = {}
#             # Convert slice to dictionary directly, avoiding iterrows
#             for (exchange, asset), row in df_slice.iterrows():
#                 key = (exchange, asset)
#                 bar = row.to_dict()

#                 # Update rolling window
#                 if key not in self.windows:
#                     self.windows[key] = deque(maxlen=self.window_size)
#                 self.windows[key].append(bar)

#                 bar_bundle[key] = bar

#             self.index += 1
#             return bar_bundle

#         else:
#             # Live mode -> fetch new bars (simulate one per asset)
#             bar_bundle = {}
#             assets = self.assets or self.api_client.get_tracked_assets()

#             for asset_info in assets:
#                 exchange, asset = asset_info
#                 bar = self.api_client.get_latest_bar(exchange, asset)
#                 key = (exchange, asset)

#                 if key not in self.windows:
#                     self.windows[key] = deque(maxlen=self.window_size)
#                 self.windows[key].append(bar)
#                 bar_bundle[key] = bar

#             return bar_bundle

#     def get_window(self, exchange, asset, n):
#         key = (exchange, asset)
#         return list(self.windows.get(key, []))[-n:]

#     def get_latest(self, exchange, asset):
#         key = (exchange, asset)
#         if key in self.windows and len(self.windows[key]) > 0:
#             return self.windows[key][-1]
#         return None

#     def has_more_data(self):
#         if self.is_historical:
#             return self.index < len(self.timestamps)
#         return True  # live mode assumed to be infinite
