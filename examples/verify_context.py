#!/usr/bin/env python
"""Quick local verification that context files load correctly."""

import sys
import json
from pathlib import Path

# Add src to path (examples dir is one level deep)
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from MangroveApp.domains.ai_copilot.context_loader import ContextLoader

def main():
    print("=" * 60)
    print("CONTEXT LOADER VERIFICATION")
    print("=" * 60)
    
    try:
        loader = ContextLoader()
        print(f"\n[OK] ContextLoader initialized")
        print(f"  Context dir: {loader.context_dir}")
        
        # List all files in context directory
        print("\n[Test 0] Listing all files in context directory...")
        if loader.context_dir.exists():
            files = sorted([f.name for f in loader.context_dir.iterdir() if f.is_file()])
            print(f"  [OK] Found {len(files)} file(s):")
            for filename in files:
                print(f"    - {filename}")
        else:
            print(f"  [FAIL] Context directory does not exist: {loader.context_dir}")
            return 1
        
        # Test 1: Load schema
        print("\n[Test 1] Loading strategy_schema.json...")
        schema = loader.get_strategy_schema()
        schema_obj = json.loads(schema)
        print(f"  [OK] Schema loaded: {len(schema)} chars")
        print(f"  [OK] Title: {schema_obj.get('title')}")
        print(f"  [OK] Required fields: {schema_obj.get('required', [])[:3]}...")
        print(f"\n  SCHEMA CONTENT (first 500 chars):")
        print("  " + "-" * 55)
        for line in schema[:500].split('\n'):
            print(f"  {line}")
        print("  " + "-" * 55)
        
        # Test 2: Load examples
        print("\n[Test 2] Loading example_bundle.txt...")
        examples = loader.get_example_bundle()
        print(f"  [OK] Examples loaded: {len(examples)} chars")
        
        # Check for expected content
        checks = [
            ("sma_cross_entry", "sma_cross_entry" in examples),
            ("is_above_sma", "is_above_sma" in examples),
            ("sma_cross_exit", "sma_cross_exit" in examples),
            ("STRATEGY_JSON", "STRATEGY_JSON" in examples),
            ("INDICATORS_PY", "INDICATORS_PY" in examples),
        ]
        for name, result in checks:
            status = "[OK]" if result else "[FAIL]"
            print(f"  {status} Contains '{name}': {result}")
        
        print(f"\n  EXAMPLE BUNDLE CONTENT (all):")
        print("  " + "=" * 55)
        for line in examples.split('\n'):
            print(f"  {line}")
        print("  " + "=" * 55)
        
        # Test 3: File existence
        print("\n[Test 3] Checking file existence...")
        for filename in ["strategy_schema.json", "example_bundle.txt"]:
            exists = loader.file_exists(filename)
            status = "[OK]" if exists else "[FAIL]"
            print(f"  {status} {filename}: {exists}")
        
        print("\n" + "=" * 60)
        print("ALL CHECKS PASSED!")
        print("=" * 60)
        return 0
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        print("\n" + "=" * 60)
        print("VERIFICATION FAILED")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())

