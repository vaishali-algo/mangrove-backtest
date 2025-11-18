"""
Simple script to demonstrate signal registration and metadata loading from database.

This script:
1. Lists all functions in RuleRegistry (before loading from DB)
2. Calls load_signals_metadata() to load signals from database
3. Lists all functions in RuleRegistry again (after loading)
4. Shows metadata loaded from database

Run in Docker:
    docker compose exec mangrove-app python /app/examples/test_signal_loading.py

Or locally (with DB running):
    python examples/test_signal_loading.py
"""

import os
import sys

# Add src to path for imports
if os.path.exists('/app'):
    # Running in Docker
    sys.path.insert(0, '/app/src')
else:
    # Running locally
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from MangroveApp.domains.indicators.registry import RuleRegistry
from MangroveApp.domains.indicators.services import load_signals_metadata, _signal_metadata_cache


def main():
    print("=" * 60)
    print("Signal Registration and Metadata Loading Test")
    print("=" * 60)
    
    # Step 1: Show RuleRegistry before loading
    print("\n[STEP 1] Functions in RuleRegistry BEFORE loading from DB:")
    print("-" * 60)
    if RuleRegistry._registry:
        for name in sorted(RuleRegistry._registry.keys()):
            func = RuleRegistry._registry[name]
            print(f"  - {name}: {func.__name__ if hasattr(func, '__name__') else type(func).__name__}")
    else:
        print("  (empty)")
    print(f"\nTotal functions: {len(RuleRegistry._registry)}")
    
    # Step 2: Show metadata cache before loading
    print("\n[STEP 2] Metadata Cache BEFORE loading from DB:")
    print("-" * 60)
    if _signal_metadata_cache:
        for name in sorted(_signal_metadata_cache.keys()):
            print(f"  - {name}")
    else:
        print("  (empty)")
    print(f"\nTotal signals in metadata: {len(_signal_metadata_cache)}")
    
    # Step 3: Load signals from database
    print("\n[STEP 3] Loading signals from database...")
    print("-" * 60)
    try:
        load_signals_metadata()
        print("[OK] load_signals_metadata() completed successfully")
    except Exception as e:
        print(f"[ERROR] Failed to load signals: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 4: Show RuleRegistry after loading
    print("\n[STEP 4] Functions in RuleRegistry AFTER loading from DB:")
    print("-" * 60)
    if RuleRegistry._registry:
        for name in sorted(RuleRegistry._registry.keys()):
            func = RuleRegistry._registry[name]
            print(f"  - {name}: {func.__name__ if hasattr(func, '__name__') else type(func).__name__}")
    else:
        print("  (empty)")
    print(f"\nTotal functions: {len(RuleRegistry._registry)}")
    
    # Step 5: Show metadata cache after loading
    print("\n[STEP 5] Metadata Cache AFTER loading from DB:")
    print("-" * 60)
    if _signal_metadata_cache:
        for name in sorted(_signal_metadata_cache.keys()):
            metadata = _signal_metadata_cache[name]
            rule_name = metadata.get("rule_name", name)
            description = metadata.get("description", "No description")
            print(f"  - {name}")
            print(f"    rule_name: {rule_name}")
            print(f"    description: {description[:60]}..." if len(description) > 60 else f"    description: {description}")
            print(f"    requires: {metadata.get('requires', [])}")
            print(f"    min_history: {metadata.get('min_history', 1)}")
            print(f"    params: {list(metadata.get('params', {}).keys())}")
    else:
        print("  (empty)")
    print(f"\nTotal signals in metadata: {len(_signal_metadata_cache)}")
    
    # Step 6: Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Functions registered: {len(RuleRegistry._registry)}")
    print(f"Signals in metadata: {len(_signal_metadata_cache)}")
    
    # Show which signals came from DB (those not in built-in list)
    built_in_signals = {"is_above_sma", "sma_cross_entry", "sma_cross_exit"}
    db_signals = set(_signal_metadata_cache.keys()) - built_in_signals
    
    if db_signals:
        print(f"\nSignals loaded from database: {sorted(db_signals)}")
    else:
        print("\nNo additional signals found in database (only built-in signals)")
    
    print("\n[OK] Test completed!")


if __name__ == "__main__":
    main()

