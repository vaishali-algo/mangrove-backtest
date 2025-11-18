# Testing custom
import pandas as pd
import MangroveApp.src.strategy.Indicators as Indicators


# Load your stock data
data = pd.read_csv("btc_2022-01-01_2025-02-27_hourly.csv")  # dataset

# Initialize
ind = Indicators.Indicators()

# REMEMBER: Data is hourly

# comparing to webull data (the data we have is GMT)
# SMA (5)
df = ind.calculate_sma(data, 5)
# Values are off slightly
# e.g., from our data:
# 25-02-27 19:00:00+00:00  ...  close: 83955.8   , SMA_5: 84536.82
# From Webull: 13:00 ...        close: 84013.94  , SMA_5: 84596.29

df = ind.calculate_distance_from_sma(df, 5)
# see sma and close value differences from the sources

# EMA (5)
df = ind.calculate_ema(df, 5)
#  Webull     Ours
#  85274.21   84809.450643
#  85026.94   84524.900429

df = ind.detect_sma_cross(df, 5, 20)
# This adds two column, one that defined when the short is over the long,
#  and the other one that only marks the crossovers

df = ind.calculate_sma_slope(df, 5)
# seems okay

df = ind.calculate_rsi(df)
# very different values between our implementation and webull
# unsure why, formula is applied correctly...
# debug another day...

df = ind.calculate_macd(df)
# Some differences, probably based on price data differences, but definetely significant...
# (looking at the signal values)
#  Webull     Ours
#  -425.96   -392.156385
#  -395.87   -399.497134
#  -389.30   -413.420609
#  -408.28   -438.161153
