-- Seed three built-in signals into the signals table

-- is_above_sma
INSERT INTO signals (name, code, params, description)
VALUES (
  'is_above_sma',
  $$@RuleRegistry.register("is_above_sma")
def is_above_sma(df: pd.DataFrame, period: int) -> bool:
    closes = df["Close"]
    if len(closes) < period:
        return False
    sma = closes[-period:].mean()
    return closes.iloc[-1] > sma$$,
  '{
    "rule_name": "is_above_sma",
    "description": "Check if current price is above Simple Moving Average",
    "requires": ["Close"],
    "min_history": 1,
    "params": {
      "period": {
        "type": "int",
        "description": "SMA period in bars",
        "min": 1,
        "max": 1000,
        "optional": false
      }
    }
  }'::jsonb,
  'Check if current price is above Simple Moving Average'
)
ON CONFLICT (name) DO UPDATE
SET code = EXCLUDED.code,
    params = EXCLUDED.params,
    description = EXCLUDED.description;

-- sma_cross_entry
INSERT INTO signals (name, code, params, description)
VALUES (
  'sma_cross_entry',
  $$@RuleRegistry.register("sma_cross_entry")
def sma_cross_entry(df: pd.DataFrame, fast: int, slow: int) -> bool:
    closes = df["Close"]
    if len(closes) < slow:
        return False
    fast_sma = closes.rolling(window=fast).mean()
    slow_sma = closes.rolling(window=slow).mean()
    if len(fast_sma) < 2 or len(slow_sma) < 2:
        return False
    current_fast = fast_sma.iloc[-1]
    current_slow = slow_sma.iloc[-1]
    prev_fast = fast_sma.iloc[-2]
    prev_slow = slow_sma.iloc[-2]
    return prev_fast <= prev_slow and current_fast > current_slow$$,
  '{
    "rule_name": "sma_cross_entry",
    "description": "Detect when fast SMA crosses above slow SMA (bullish entry signal)",
    "requires": ["Close"],
    "min_history": 2,
    "params": {
      "fast": { "type": "int", "description": "Fast SMA period in bars", "min": 1, "max": 500, "optional": false },
      "slow": { "type": "int", "description": "Slow SMA period in bars", "min": 1, "max": 1000, "optional": false }
    }
  }'::jsonb,
  'Detect when fast SMA crosses above slow SMA (bullish entry signal)'
)
ON CONFLICT (name) DO UPDATE
SET code = EXCLUDED.code,
    params = EXCLUDED.params,
    description = EXCLUDED.description;

-- sma_cross_exit
INSERT INTO signals (name, code, params, description)
VALUES (
  'sma_cross_exit',
  $$@RuleRegistry.register("sma_cross_exit")
def sma_cross_exit(df: pd.DataFrame, fast: int, slow: int) -> bool:
    closes = df["Close"]
    if len(closes) < slow:
        return False
    fast_sma = closes.rolling(window=fast).mean()
    slow_sma = closes.rolling(window=slow).mean()
    if len(fast_sma) < 2 or len(slow_sma) < 2:
        return False
    current_fast = fast_sma.iloc[-1]
    current_slow = slow_sma.iloc[-1]
    prev_fast = fast_sma.iloc[-2]
    prev_slow = slow_sma.iloc[-2]
    return prev_fast >= prev_slow and current_fast < current_slow$$,
  '{
    "rule_name": "sma_cross_exit",
    "description": "Detect when fast SMA crosses below slow SMA (bearish exit signal)",
    "requires": ["Close"],
    "min_history": 2,
    "params": {
      "fast": { "type": "int", "description": "Fast SMA period in bars", "min": 1, "max": 500, "optional": false },
      "slow": { "type": "int", "description": "Slow SMA period in bars", "min": 1, "max": 1000, "optional": false }
    }
  }'::jsonb,
  'Detect when fast SMA crosses below slow SMA (bearish exit signal)'
)
ON CONFLICT (name) DO UPDATE
SET code = EXCLUDED.code,
    params = EXCLUDED.params,
    description = EXCLUDED.description;


