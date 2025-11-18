import requests
import json
from datetime import datetime
import pandas as pd
import numpy as np

from MangroveApp.utils import Utils

# valid exchanges and periods
exchanges = ["BITSTAMP", "BINANCE", "BINANCEUS", "KRAKEN", "COINBASE"]
periods = ["5MIN", "15MIN", "1HRS", "4HRS", "1DAY", "7DAY", "1MTH"]


assets = {
    "BTC": "COINBASE",
    "ETH": "KRAKEN",
    "LTC": "KRAKEN",
    "XRP": "BITSTAMP",
    "DOGE": "COINBASE",
    "XLM": "KRAKEN",
    "ADA": "BINANCEUS",
    "LINK": "COINBASE",
    "SOL": "KRAKEN",
    "RENDER": "KRAKEN",
    "FIL": "BINANCEUS",
    "ALGO": "KRAKEN",
    "PAXG": "BINANCEUS",
    "HBAR": "BITSTAMP",
    "MANA": "COINBASE",
    "BAND": "BITSTAMP",
    "UNI": "KRAKEN",
    "QNT": "KRAKEN",
    "SUI": "COINBASE",
    "PYTH": "BITSTAMP",
    "ONDO": "KRAKEN",
    "XDC": "BITSTAMP",
}


# read the symbol data
# dictionary to hold symbols
# formatted <exchange>_<type>_<crypto>_<currency>
# where type is spot, future, option, ... etc
# currency is USD, EUR, ... etc
symbols = {}
with open("coinapi_symbols_simple2.json", "r") as json_file:
    symbols = json.load(json_file)


# function to get the symbol based on crypto and exchange
def get_symbol(crypto="BTC", exchange="KRAKEN", symbols_dict={}):
    if crypto in symbols_dict:
        if exchange in symbols_dict[crypto]["exchanges"]:
            index = symbols_dict[crypto]["exchanges"].index(exchange)
            return symbols_dict[crypto]["symbols"][index]
    return None


# function to get OHLCV using coinapi
# has default parameters for everything except api key
def fetch_ohlcv(
    symbol="BITSTAMP_SPOT_BTC_USD",
    period="1DAY",
    time_start="2024-01-01T00:00:00",  # T separates date from time, 24 hr format
    time_end=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    limit=1000,
    api_key="",
):
    if time_end == None:
        url = f"https://rest.coinapi.io/v1/ohlcv/{symbol}/history?period_id={period}&time_start={time_start}&limit={limit}"
    else:
        url = f"https://rest.coinapi.io/v1/ohlcv/{symbol}/history?period_id={period}&time_start={time_start}&time_end={time_end}&limit={limit}"

    headers = {"X-CoinAPI-Key": api_key}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        if response.content:
            return response.json()
        else:
            print("Response is empty.")
            return None
    else:
        print(f"Failed to fetch data. Status code: {response.status_code}")
        return None


def add_features(df):
    # Load DataFrame (Assuming it has 'time_period_start' column)
    df["time_period_start"] = pd.to_datetime(df["time_period_start"])

    # Create sinusoidal features
    df["sin_hour"] = np.sin(2 * np.pi * df["time_period_start"].dt.hour / 24)

    df["sin_day_of_week"] = np.sin(2 * np.pi * df["time_period_start"].dt.dayofweek / 7)

    df["sin_day_of_year"] = np.sin(
        2 * np.pi * df["time_period_start"].dt.dayofyear / 365
    )

    # Compute Bitcoin Halving Cycle Position
    # df["halving_position"] = df["time_period_start"].apply(get_halving_position)

    df["avg_price"] = (
        df["price_open"] + df["price_low"] + df["price_high"] + df["price_close"]
    ) / 4

    # Convert BTC volume to USD
    df["volume_traded_usd"] = df["volume_traded"] * df["avg_price"]


def download_data(assets=assets):
    for symbol, exchange in assets.items():
        # get the proper symbol, defaults to kraken exchange if no exchange is provided
        _symbol = f"{exchange}_SPOT_{symbol}_USD"
        d = fetch_ohlcv(
            symbol=_symbol,
            period=period,
            time_start="2020-01-01",
            time_end=None,
            api_key=API_KEY,
            limit=99999,
        )
        df = pd.DataFrame(d)
        del d
        print(len(df))
        df["time_close"] = pd.to_datetime(df["time_close"], errors="raise")
        start_date = df["time_close"].min()
        end_date = df["time_close"].max()
        start_date_str = start_date.strftime("%Y-%m-%d-%H")
        end_date_str = end_date.strftime("%Y-%m-%d-%H")
        add_features(df)
        df.drop(columns=["time_open", "time_close"], inplace=True)
        Utils.save_df(
            f"data/{symbol.lower()}_{exchange.lower()}_{start_date_str}_{end_date_str}_{period}.csv",
            df,
        )

        # df.to_csv(f'data/{symbol.lower()}_{exchange.lower()}_{start_date_str}_{end_date_str}_{period}.csv')
