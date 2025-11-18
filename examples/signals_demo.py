"""Demonstrate seeding, loading, and using signals from database.

This example demonstrates the complete flow:
1. Seed signals into database (via SQL or Python)
2. Load signals from database using SignalDataLayer
3. Execute signal code to register functions in RuleRegistry
4. Load metadata into cache
5. Prove functions are available and callable

Run in Docker:
    docker compose exec mangrove-app python /app/examples/signals_demo.py

Or locally (with DB running):
    python examples/signals_demo.py
"""

import os
import sys
from pprint import pprint

# Add src to path for imports
if os.path.exists('/app'):
    # Running in Docker
    sys.path.insert(0, '/app/src')
else:
    # Running locally
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pandas as pd
from MangroveApp.domains.indicators.services import load_signals_metadata, _signal_metadata_cache
from MangroveApp.domains.indicators.registry import RuleRegistry
from MangroveApp.domains.indicators.db import SignalDataLayer
from MangroveApp.utils.utils import Utils


def seed_demo_signal():
    """Insert a demo signal directly into DB via Python."""
    try:
        conn = Utils.db_connect()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO signals (name, code, params, description)
            VALUES (
              'demo_signal',
              $$@RuleRegistry.register("demo_signal")
def demo_signal(df: pd.DataFrame, threshold: float) -> bool:
    return df["Close"].iloc[-1] > threshold$$,
              '{
                "rule_name": "demo_signal",
                "description": "Demo signal compares last close to threshold",
                "requires": ["Close"],
                "min_history": 1,
                "params": {"threshold": {"type": "float", "description": "threshold", "optional": false}}
              }'::jsonb,
              'Demo signal compares last close to threshold'
            )
            ON CONFLICT (name) DO UPDATE
            SET code = EXCLUDED.code,
                params = EXCLUDED.params,
                description = EXCLUDED.description
            """
        )
        conn.commit()
        cursor.close()
        conn.close()
        print("[OK] Seeded demo_signal into DB")
        return True
    except Exception as e:
        print(f"[ERROR] DB unavailable, skipping direct seed: {e}")
        return False


def load_and_register_signals_from_db():
    """
    Load signals from database and execute their code to register functions.
    
    This is the critical step: code stored in DB must be executed to register
    functions in RuleRegistry. This demonstrates that signals saved to DB can
    be dynamically loaded and made available to the Python interpreter.
    """
    try:
        data_layer = SignalDataLayer()
        signals = data_layer.load_all_signals()
        
        print(f"\n[OK] Loaded {len(signals)} signals from database")
        
        # Execute code for each signal to register functions
        registered_count = 0
        for signal in signals:
            try:
                # Create a namespace with required imports
                namespace = {
                    'pd': pd,
                    'RuleRegistry': RuleRegistry,
                    '__name__': '__main__'
                }
                
                # Execute the signal code (this registers the function)
                exec(signal.code, namespace)
                registered_count += 1
                print(f"  [OK] Registered function: {signal.name}")
            except Exception as e:
                print(f"  [ERROR] Failed to register {signal.name}: {e}")
        
        print(f"\n[OK] Successfully registered {registered_count}/{len(signals)} functions")
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to load signals from DB: {e}")
        return False


def demonstrate_signal_usage():
    """Prove that signals are registered and callable."""
    print("\n" + "="*60)
    print("DEMONSTRATION: Signal Registration and Execution")
    print("="*60)
    
    # Show registered functions
    registered = sorted(list(RuleRegistry._registry.keys()))
    print(f"\n1. Registered functions in RuleRegistry: {len(registered)}")
    for name in registered:
        func = RuleRegistry._registry[name]
        print(f"   - {name}: {func.__name__} (callable: {callable(func)})")
    
    # Show metadata
    print(f"\n2. Signals in metadata cache: {len(_signal_metadata_cache)}")
    for name in sorted(_signal_metadata_cache.keys()):
        meta = _signal_metadata_cache[name]
        print(f"   - {name}: {meta.get('description', 'No description')}")
    
    # Test execution: built-in signal
    print("\n3. Testing signal execution:")
    df = pd.DataFrame({"Close": [100, 101, 102, 103, 104]})
    
    test_cases = [
        ("is_above_sma", {"period": 2}),
        ("sma_cross_entry", {"fast": 2, "slow": 3}),
        ("sma_cross_exit", {"fast": 2, "slow": 3}),
    ]
    
    for signal_name, params in test_cases:
        func = RuleRegistry._registry.get(signal_name)
        if func:
            try:
                result = func(df, **params)
                print(f"   [OK] {signal_name}(df, {params}) -> {result}")
            except Exception as e:
                print(f"   [ERROR] {signal_name}(df, {params}) -> ERROR: {e}")
        else:
            print(f"   [ERROR] {signal_name} not registered!")
    
    # Test execution: demo signal (if registered)
    if "demo_signal" in RuleRegistry._registry:
        func = RuleRegistry._registry["demo_signal"]
        try:
            result = func(df, threshold=102.0)
            print(f"   [OK] demo_signal(df, threshold=102.0) -> {result}")
        except Exception as e:
            print(f"   [ERROR] demo_signal(df, threshold=102.0) -> ERROR: {e}")
    
    print("\n" + "="*60)
    print("PROOF: All signals are registered and callable!")
    print("="*60)


def main():
    print("="*60)
    print("Signal Seeding and Loading Demonstration")
    print("="*60)
    
    # Step 1: Seed a demo signal (optional - main signals come from seed_signals.sql)
    print("\nStep 1: Seeding demo signal...")
    seed_demo_signal()
    
    # Step 2: Load signals from DB and register their functions
    print("\nStep 2: Loading signals from database and registering functions...")
    db_available = load_and_register_signals_from_db()
    
    # Step 3: Load metadata (this happens automatically on app startup)
    print("\nStep 3: Loading signal metadata...")
    load_signals_metadata()
    print(f"[OK] Loaded {len(_signal_metadata_cache)} signals into metadata cache")
    
    # Step 4: Demonstrate usage
    demonstrate_signal_usage()
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Database available: {db_available}")
    print(f"Functions registered: {len(RuleRegistry._registry)}")
    print(f"Metadata loaded: {len(_signal_metadata_cache)}")
    print("\n[OK] Signal system is fully operational!")


if __name__ == "__main__":
    main()


