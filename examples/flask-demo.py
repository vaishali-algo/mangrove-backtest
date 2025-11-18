#!/usr/bin/env python3
"""
Flask API Demo - Clean and Simple

This script demonstrates how to use the Flask endpoints to replicate the main.py results.
No icons, no bloat - just clean API calls and results.
"""

import json
import requests
import time
import os

# Configuration
BASE_URL = "http://localhost:5001"

# Sample strategy configuration (matching what main.py would use)
SAMPLE_STRATEGY = {
  "name": "sma_cross",
  "asset": "BTC",
  "exchange": "COINBASE",
  "rules": {
    "entry": [
        {
        "type": "sma_cross_entry",
        "timeframe": "1HR",
        "params": {
            "fast": 18,
            "slow": 48
        }
        },
        {
        "type": "is_above_sma",
        "timeframe": "1D",
        "params": {
            "period": 20
        }
        }
    ],
    "exit": [
        {
        "type": "sma_cross_exit",
        "timeframe": "1HR",
        "params": {
            "fast": 18,
            "slow": 48
        }
        }
    ]
  },
  "stop_loss_pct": 0.05,
  "reward_factor": 1,
  "source_type": "local",
  "source_config": {"path": "examples/strategies"}
}

# Backtest configuration (matching main.py parameters)
BACKTEST_CONFIG = {
    "data_files": {
        "hourly": "btc_coinbase_2020-01-01-00_2025-04-26-23_1HRS.csv",
        "daily": "btc_coinbase_2020-01-01-00_2025-04-26-23_1D.csv"
    },
    "asset": "btc",
    "interval": "1HRS",
    "exchange": "coinbase",
    "initial_balance": 1000000,
    "min_balance_threshold": 0.1,
    "min_trade_amount": 1000,
    "max_open_positions": 1000,
    "max_trades_per_day": 10000,
    "max_risk_per_trade": 0.01,
    "max_units_per_trade": 100000,
    "max_trade_amount": 100000,
    "volatility_window": 24,
    "target_volatility": 0.02,
    "volatility_mode": "stddev",
    "enable_volatility_adjustment": False,
    "cooldown_bars": 24,
    "daily_momentum_limit": 3,
    "weekly_momentum_limit": 3,
    "max_hold_time_hours": None,
    "strategy_dir": "examples/strategies"  # Use local strategy directory
}


def test_flask_endpoints():
    """Test the Flask endpoints to replicate main.py results"""
    print("Flask API Demo - Replicating main.py Results")
    print("=" * 50)
    
    # Ensure strategy directory exists
    strategy_dir = "examples/strategies"
    if not os.path.exists(strategy_dir):
        os.makedirs(strategy_dir, exist_ok=True)
        print(f"Created strategy directory: {strategy_dir}")
    
    # Step 1: Health checks
    print("1. Checking service health...")
    try:
        # Check backtesting service
        response = requests.get(f"{BASE_URL}/backtesting/health", timeout=5)
        if response.status_code == 200:
            print("   Backtesting service: OK")
        else:
            print(f"   Backtesting service: FAILED ({response.status_code})")
            return
        
        # Check strategies service
        response = requests.get(f"{BASE_URL}/strategies/health", timeout=5)
        if response.status_code == 200:
            print("   Strategies service: OK")
        else:
            print(f"   Strategies service: FAILED ({response.status_code})")
            return
            
    except requests.RequestException as e:
        print(f"   Connection failed: {e}")
        print("   Make sure Flask app is running: python examples/backtest-demo.py server")
        return
    
    # Step 2: Create a strategy (if it doesn't exist)
    print("\n2. Setting up strategy...")
    try:
        # First, try to get the strategy
        response = requests.get(f"{BASE_URL}/strategies/strategies/{SAMPLE_STRATEGY['name']}", timeout=10)
        
        if response.status_code == 404:
            # Strategy doesn't exist, create it
            print("   Creating strategy...")
            print(f"   Strategy config: {json.dumps(SAMPLE_STRATEGY, indent=2)}")
            
            response = requests.post(
                f"{BASE_URL}/strategies/strategies",
                json=SAMPLE_STRATEGY,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 201:
                print("   Strategy created successfully")
            else:
                print(f"   Strategy creation failed: {response.status_code}")
                print(f"   Error: {response.json()}")
                return
        elif response.status_code == 200:
            print("   Strategy already exists")
        else:
            print(f"   Strategy check failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return
            
    except requests.RequestException as e:
        print(f"   Strategy setup failed: {e}")
        return
    
    # Step 3: Run backtest
    print("\n3. Running backtest...")
    try:
        start_time = time.time()
        
        print(f"   Backtest config: {json.dumps(BACKTEST_CONFIG, indent=2)}")
        
        response = requests.post(
            f"{BASE_URL}/backtesting/backtest",
            json=BACKTEST_CONFIG,
            headers={"Content-Type": "application/json"},
            timeout=120  # Allow 2 minutes for backtest
        )
        
        execution_time = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            print("   Backtest completed successfully")
            print(f"   Execution time: {execution_time:.2f} seconds")
            
            # Display results in the same format as main.py
            print("\n" + "=" * 50)
            print("BACKTEST RESULTS")
            print("=" * 50)
            
            metrics = result.get('metrics', {})
            
            # Format the results to match main.py output
            results = {
                'annual_return': metrics.get('annual_return', 0),
                'avg_daily_return': metrics.get('avg_daily_return', 0),
                'ending_balance': metrics.get('ending_balance', 0),
                'irr_annualized': metrics.get('irr_annualized', 0),
                'irr_daily': metrics.get('irr_daily', 0),
                'max_drawdown': metrics.get('max_drawdown', 0),
                'max_drawdown_duration': metrics.get('max_drawdown_duration', 0),
                'num_days': metrics.get('num_days', 0),
                'sharpe_ratio': metrics.get('sharpe_ratio', 0),
                'sortino_ratio': metrics.get('sortino_ratio', 0),
                'starting_balance': BACKTEST_CONFIG['initial_balance'],
                'total_trades': result.get('trade_count', 0),
                'win_rate': metrics.get('win_rate', 0)
            }
            
            # Print results in the same format as main.py
            print(json.dumps(results, indent=2, default=str))
            
            # Additional info
            print(f"\nStrategies used: {result.get('strategy_names', [])}")
            print(f"API execution time: {result.get('execution_time_seconds', 0):.2f} seconds")
            
        else:
            print(f"   Backtest failed: {response.status_code}")
            print(f"   Error: {response.json()}")
            return
            
    except requests.RequestException as e:
        print(f"   Backtest request failed: {e}")
        return
    
    print("\n" + "=" * 50)
    print("Demo completed successfully!")
    print("The Flask API produced results matching main.py format.")


def print_curl_commands():
    """Print the curl commands used in this demo"""
    print("\nCURL Commands Used:")
    print("-" * 30)
    
    print("1. Health Check:")
    print(f"curl -X GET {BASE_URL}/backtesting/health")
    
    print("\n2. Create Strategy:")
    print(f"curl -X POST {BASE_URL}/strategies/strategies \\")
    print("  -H 'Content-Type: application/json' \\")
    print(f"  -d '{json.dumps(SAMPLE_STRATEGY)}'")
    
    print("\n3. Run Backtest:")
    print(f"curl -X POST {BASE_URL}/backtesting/backtest \\")
    print("  -H 'Content-Type: application/json' \\")
    print(f"  -d '{json.dumps(BACKTEST_CONFIG)}'")


if __name__ == "__main__":
    test_flask_endpoints()
    print_curl_commands()
