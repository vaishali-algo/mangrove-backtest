"""Service layer for signal management and evaluation."""
import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional

from MangroveApp.domains.indicators.registry import RuleRegistry
from MangroveApp.domains.indicators.db import SignalDataLayer
from MangroveApp.domains.indicators.exceptions import SignalNotFoundError, InvalidSignalError
from MangroveApp.domains.indicators.validation import validate_signal
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)

# Singleton instance of SignalDataLayer
_signal_data_layer = SignalDataLayer()

# Runtime cache of signal metadata (loaded at app startup)
_signal_metadata_cache: Dict[str, Dict[str, Any]] = {}


def load_signals_metadata():
    """
    Load signal metadata from signals_metadata.json and database.
    
    This function is called once during app startup to:
    1. Load default signal metadata from signals_metadata.json
    2. Load and execute signal code from database to register functions
    3. Populate the _signal_metadata_cache with combined metadata
    
    The signals_metadata.json provides the baseline metadata for built-in signals.
    Database signals can override or extend this metadata.
    
    Signals are registered only once - if a signal name already exists in RuleRegistry,
    it will not be re-registered.
    """
    global _signal_metadata_cache
    
    # Load default signals metadata from JSON file
    metadata_file = Path(__file__).parent / "signals_metadata.json"
    default_signals = {}
    
    try:
        with open(metadata_file, 'r') as f:
            default_signals = json.load(f)
        logger.info(f"Loaded default signal metadata from {metadata_file.name}: {len(default_signals)} signals")
    except Exception as e:
        logger.error(f"Failed to load {metadata_file.name}: {e}", exc_info=True)
        # Continue anyway - will try to load from DB
    
    # Start with defaults
    _signal_metadata_cache.clear()
    _signal_metadata_cache.update(default_signals)
    
    try:
        # Load database signals and register their code
        signals = _signal_data_layer.load_all_signals()
        
        registered_count = 0
        failed_count = 0
        
        for signal in signals:
            # Register function by executing code (only if not already registered)
            if signal.name not in RuleRegistry._registry:
                try:
                    # Create namespace with required imports for signal code execution
                    namespace = {
                        'pd': pd,
                        'RuleRegistry': RuleRegistry,
                        '__name__': '__main__'
                    }
                    
                    # Execute the signal code (this registers the function via @RuleRegistry.register)
                    exec(signal.code, namespace)
                    registered_count += 1
                    logger.debug(f"Registered function from DB: {signal.name}")
                except Exception as e:
                    failed_count += 1
                    logger.error(
                        f"Failed to register signal '{signal.name}' from database: {e}",
                        exc_info=True
                    )
                    continue
            else:
                logger.debug(f"Signal '{signal.name}' already registered, skipping code execution")
            
            # Load metadata from DB (overrides defaults if present)
            if isinstance(signal.params, dict) and signal.params:
                _signal_metadata_cache[signal.name] = signal.params
            else:
                # Use DB signal info if not already in cache
                if signal.name not in _signal_metadata_cache:
                    _signal_metadata_cache[signal.name] = {
                        "rule_name": signal.name,
                        "description": signal.description,
                        "requires": ["Close"],
                        "min_history": 1,
                        "params": {}
                    }
        
        logger.info(
            f"Loaded signals from DB: {len(signals)} total, "
            f"{registered_count} functions registered, "
            f"{failed_count} failed, "
            f"{len(_signal_metadata_cache)} total in metadata cache"
        )
        
    except Exception as e:
        logger.warning(f"Database unavailable: {str(e)}")
        # Continue with defaults loaded from JSON
        logger.info(f"Using {len(_signal_metadata_cache)} signal(s) from signals_metadata.json")




def list_signals(limit: int = 50, offset: int = 0) -> Dict[str, Any]:
    """
    List all available signals with their metadata (built-in + database).
    
    Args:
        limit: Maximum number of signals to return (default: 50)
        offset: Pagination offset (default: 0)
    
    Returns:
        Dictionary with 'signals' list, 'total', 'limit', 'offset'
    """
    signals = []
    built_in_names = set()
    
    # Built-in signals from metadata (always included)
    for name, metadata in _signal_metadata_cache.items():
        built_in_names.add(name)
        signal_dict = {
            "name": name,
            "category": "built-in",
            "metadata": {
                "rule_name": metadata["rule_name"],
                "description": metadata["description"],
                "requires": metadata["requires"],
                "min_history": metadata["min_history"],
                "params": metadata["params"]
            }
        }
        signals.append(signal_dict)
    
    # Database signals (exclude duplicates with built-in)
    try:
        db_result = _signal_data_layer.list_signals(limit=limit, offset=offset)
        db_total = db_result.get("total", 0)
        
        for signal in db_result.get("signals", []):
            # Skip if already in built-in signals
            if signal.name not in built_in_names:
                # Use metadata from cache if available, otherwise construct from signal
                if signal.name in _signal_metadata_cache:
                    metadata = _signal_metadata_cache[signal.name]
                else:
                    # Construct minimal metadata from signal entity
                    metadata = {
                        "rule_name": signal.name,
                        "description": signal.description,
                        "requires": signal.params.get("requires", ["Close"]) if isinstance(signal.params, dict) else ["Close"],
                        "min_history": signal.params.get("min_history", 1) if isinstance(signal.params, dict) else 1,
                        "params": signal.params.get("params", {}) if isinstance(signal.params, dict) else signal.params
                    }
                
                signal_dict = {
                    "name": signal.name,
                    "category": "database",
                    "metadata": metadata,
                    "code": signal.code,  # Include code for database signals
                    "usage_count": signal.usage_count
                }
                signals.append(signal_dict)
        
        total = len(built_in_names) + db_total
    except Exception as e:
        logger.warning(f"Failed to load signals from database: {e}", exc_info=True)
        # Fallback to built-in signals only
        total = len(signals)
    
    logger.info(f"Listed {len(signals)} signals (total available: {total})")
    return {
        "signals": signals,
        "total": total,
        "limit": limit,
        "offset": offset
    }


def get_signal(name: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve detailed metadata for a specific signal.
    
    Checks metadata cache first (built-in signals), then database.
    
    Args:
        name: Signal name
        
    Returns:
        Signal detail dictionary or None if not found
        
    Raises:
        SignalNotFoundError: If signal is not found in either location
    """
    # First check built-in signals (metadata cache)
    if name in _signal_metadata_cache:
        metadata = _signal_metadata_cache[name]
        signal_dict = {
            "name": name,
            "category": "built-in",
            "metadata": {
                "rule_name": metadata["rule_name"],
                "description": metadata["description"],
                "requires": metadata["requires"],
                "min_history": metadata["min_history"],
                "params": metadata["params"]
            }
        }
        logger.info(f"Retrieved built-in signal '{name}'")
        return signal_dict
    
    # Check database
    try:
        signal = _signal_data_layer.get_signal_by_name(name)
        
        # Use metadata from cache if available, otherwise construct from signal
        if signal.name in _signal_metadata_cache:
            metadata = _signal_metadata_cache[signal.name]
        else:
            # Construct minimal metadata from signal entity
            metadata = {
                "rule_name": signal.name,
                "description": signal.description,
                "requires": signal.params.get("requires", ["Close"]) if isinstance(signal.params, dict) else ["Close"],
                "min_history": signal.params.get("min_history", 1) if isinstance(signal.params, dict) else 1,
                "params": signal.params.get("params", {}) if isinstance(signal.params, dict) else signal.params
            }
        
        signal_dict = {
            "name": signal.name,
            "category": "database",
            "metadata": metadata,
            "code": signal.code,  # Include code for database signals
            "usage_count": signal.usage_count
        }
        
        logger.info(f"Retrieved database signal '{name}'")
        return signal_dict
        
    except SignalNotFoundError:
        logger.warning(f"Signal '{name}' not found in built-in or database")
        raise
    except Exception as e:
        logger.error(f"Error retrieving signal '{name}' from database: {e}", exc_info=True)
        raise SignalNotFoundError(f"Signal '{name}' not found")


def evaluate_signal(name: str, market_data: List[Dict[str, Any]], parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate a signal against market data with given parameters.
    
    Uses the same pattern as Strategy.generate_entry_signal() and Strategy.generate_exit_signal():
    - Constructs a rule dict: {"type": name, "params": parameters}
    - Calls RuleRegistry.evaluate(rule, df) to execute the signal
    
    Args:
        name: Signal name (must be registered in RuleRegistry)
        market_data: List of market data bars (each bar is a dict)
        parameters: Signal parameters (passed as rule["params"])
        
    Returns:
        Dictionary with success, result, and optional error
    """
    # Check if signal is registered (same check as RuleRegistry.evaluate does)
    if name not in RuleRegistry._registry:
        logger.warning(f"Signal '{name}' not found in registry")
        return {
            "success": False,
            "result": False,
            "error": f"Signal '{name}' not found"
        }
    
    try:
        # Convert market data to DataFrame
        df = pd.DataFrame(market_data)
        
        # Validate required columns exist
        metadata = _signal_metadata_cache.get(name)
        if metadata:
            # "requires" = DataFrame column names the signal needs from market data
            # (e.g., ["Close", "Volume"] - these are checked in the DataFrame)
            required_cols = metadata.get("requires", [])
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                error_msg = f"Missing required columns: {', '.join(missing_cols)}"
                logger.warning(f"Signal evaluation failed for '{name}': {error_msg}")
                return {
                    "success": False,
                    "result": False,
                    "error": error_msg
                }
            
            # Validate minimum history
            min_history = metadata.get("min_history", 1)
            if len(df) < min_history:
                error_msg = f"Insufficient market data: need {min_history} bars, got {len(df)}"
                logger.warning(f"Signal evaluation failed for '{name}': {error_msg}")
                return {
                    "success": False,
                    "result": False,
                    "error": error_msg
                }
        
        # Construct rule dict in the same format as Strategy uses
        # This matches the pattern: RuleRegistry.evaluate(rule, df) where rule = {"type": "...", "params": {...}}
        rule = {
            "type": name,
            "params": parameters
        }
        
        # Evaluate using RuleRegistry.evaluate() - same pattern as Strategy.generate_entry_signal()
        result = RuleRegistry.evaluate(rule, df)
        
        # Convert numpy bool to Python bool
        if hasattr(result, 'item'):
            result = result.item()
        
        logger.info(f"Signal '{name}' evaluated successfully: {result}")
        return {
            "success": True,
            "result": result
        }
        
    except ValueError as e:
        # RuleRegistry.evaluate raises ValueError for unknown rule type
        error_msg = f"Signal evaluation failed for '{name}': {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "result": False,
            "error": error_msg
        }
    except TypeError as e:
        error_msg = f"Invalid parameters for signal '{name}': {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "result": False,
            "error": error_msg
        }
    except Exception as e:
        error_msg = f"Error evaluating signal '{name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "success": False,
            "result": False,
            "error": error_msg
        }


def validate_signal_params(name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate parameters for a signal against its metadata.
    
    Args:
        name: Signal name
        parameters: Parameters to validate
        
    Returns:
        Dictionary with valid flag and list of errors
    """
    if name not in _signal_metadata_cache:
        logger.warning(f"Signal '{name}' not found for validation")
        return {
            "valid": False,
            "errors": [f"Signal '{name}' not found"]
        }
    
    metadata = _signal_metadata_cache[name]
    defined_params = metadata.get("params", {})
    errors = []
    
    # Check for missing required parameters
    for param_name, param_spec in defined_params.items():
        if not param_spec.get("optional", False) and param_name not in parameters:
            errors.append(f"Required parameter missing: {param_name}")
    
    # Validate provided parameters
    for param_name, value in parameters.items():
        if param_name not in defined_params:
            # Unknown parameter - skip
            continue
        
        param_spec = defined_params[param_name]
        param_type = param_spec.get("type")
        
        # Validate type
        type_mapping = {"int": int, "float": float, "bool": bool, "str": str}
        expected_type = type_mapping.get(param_type)
        
        if expected_type and not isinstance(value, expected_type):
            errors.append(f"Parameter '{param_name}' has wrong type. Expected {param_type}, got {type(value).__name__}")
            # Skip bounds check if type is wrong
            continue
        
        # Validate bounds (only for numeric types)
        if param_type in ["int", "float"] and isinstance(value, (int, float)):
            min_val = param_spec.get("min")
            max_val = param_spec.get("max")
            
            if min_val is not None and value < min_val:
                errors.append(f"Parameter '{param_name}' {value} is below minimum {min_val}")
            if max_val is not None and value > max_val:
                errors.append(f"Parameter '{param_name}' {value} exceeds maximum {max_val}")
    
    if errors:
        logger.warning(f"Signal '{name}' parameter validation failed: {errors}")
    else:
        logger.info(f"Signal '{name}' parameters validated successfully")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


def search_signals(
    query: str,
    search_type: str = "name",
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    """
    Search signals by name, params, or keywords.
    
    Args:
        query: Search query string
        search_type: 'name', 'params', or 'keywords' (default: 'name')
        limit: Maximum results (default: 50)
        offset: Pagination offset (default: 0)
        
    Returns:
        Dictionary with 'signals' list, 'total', 'limit', 'offset', 'search_type'
    """
    try:
        # Search database signals
        db_result = _signal_data_layer.search_signals(
            query=query,
            search_type=search_type,
            limit=limit,
            offset=offset
        )
        
        # Convert Signal entities to dict format
        signals = []
        for signal in db_result.get("signals", []):
            # Use metadata from cache if available, otherwise construct from signal
            if signal.name in _signal_metadata_cache:
                metadata = _signal_metadata_cache[signal.name]
            else:
                # Construct minimal metadata from signal entity
                metadata = {
                    "rule_name": signal.name,
                    "description": signal.description,
                    "requires": signal.params.get("requires", ["Close"]) if isinstance(signal.params, dict) else ["Close"],
                    "min_history": signal.params.get("min_history", 1) if isinstance(signal.params, dict) else 1,
                    "params": signal.params.get("params", {}) if isinstance(signal.params, dict) else signal.params
                }
            
            signal_dict = {
                "name": signal.name,
                "category": "database",
                "metadata": metadata,
                "code": signal.code,
                "usage_count": signal.usage_count
            }
            signals.append(signal_dict)
        
        logger.info(f"Searched signals: found {len(signals)} results for '{query}' (type: {search_type})")
        
        return {
            "signals": signals,
            "total": db_result.get("total", 0),
            "limit": limit,
            "offset": offset,
            "search_type": search_type
        }
        
    except Exception as e:
        logger.error(f"Error searching signals: {e}", exc_info=True)
        # Return empty results on error
        return {
            "signals": [],
            "total": 0,
            "limit": limit,
            "offset": offset,
            "search_type": search_type
        }


def create_signal(name: str, code: str, params: Dict[str, Any], description: str):
    """
    Create a new signal in the signal bank with validation.
    
    Validates signal code before storing:
    1. Syntax validation - code is valid Python with correct function signature
    2. Metadata validation - JSON params match function definition
    3. Execution validation - code runs without errors with test data
    4. Trade validation - signal produces meaningful results (both True and False)
    
    Args:
        name: Signal name (will be normalized to lowercase)
        code: Python function code
        params: Parameter definitions (dict)
        description: Signal description
        
    Returns:
        Created Signal entity
        
    Raises:
        DuplicateSignalError: If signal name already exists
        InvalidSignalError: If signal validation fails
    """
    logger.info(f"Creating signal '{name}'")
    
    try:
        # Extract rule_name from params or use signal name
        rule_name = params.get("rule_name", name.lower())
        
        # Validate signal code before storing
        logger.info(f"Validating signal '{name}'")
        validation_result = validate_signal(
            code=code,
            params=params,
            description=description,
            rule_name=rule_name
        )
        
        # Check validation results
        if not validation_result["valid"]:
            error_msg = "; ".join(validation_result["errors"])
            logger.warning(f"Signal validation failed for '{name}': {error_msg}")
            raise InvalidSignalError(f"Signal validation failed: {error_msg}")
        
        logger.info(
            f"Signal validation passed for '{name}'",
            extra={
                "syntax_valid": validation_result["syntax_valid"],
                "metadata_valid": validation_result["metadata_valid"],
                "execution_valid": validation_result["execution_valid"],
                "trades_valid": validation_result["trades_valid"]
            }
        )
        
        # Validation passed, now create signal
        signal = _signal_data_layer.create_signal(
            name=name,
            code=code,
            params=params,
            description=description
        )
        
        logger.info(f"Signal '{name}' created successfully", extra={"signal_id": signal.id})
        return signal
        
    except InvalidSignalError:
        # Re-raise validation errors
        raise
    except Exception as e:
        logger.error(f"Error creating signal '{name}': {e}", exc_info=True)
        raise

