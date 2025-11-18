"""Response models for the indicators API."""
from dataclasses import dataclass
from typing import List, Optional, Dict, Any


@dataclass
class SignalListResponse:
    """
    Response containing a paginated list of all signals.
    
    Attributes:
        signals: List of signal dictionaries (each with name, category, metadata, etc.)
        total: Total number of signals available (built-in + database)
        limit: Maximum number of results requested
        offset: Pagination offset
    """
    signals: List[Dict[str, Any]]
    total: int
    limit: int
    offset: int


@dataclass
class SignalDetailResponse:
    """
    Response containing detailed information about a specific signal.
    
    Attributes:
        name: Signal name
        category: Signal category ("built-in" or "database")
        metadata: Signal metadata (rule_name, description, requires, min_history, params)
        code: Optional Python code (only for database signals)
        usage_count: Optional usage count (only for database signals)
    """
    name: str
    category: str
    metadata: Dict[str, Any]
    code: Optional[str] = None
    usage_count: Optional[int] = None


@dataclass
class SignalEvaluationResponse:
    """
    Response from signal evaluation.
    
    Attributes:
        success: Whether evaluation succeeded
        result: Boolean result (True if signal condition met, False otherwise)
        error: Optional error message if evaluation failed
    """
    success: bool
    result: Optional[bool] = None
    error: Optional[str] = None


@dataclass
class SignalValidationResponse:
    """
    Response from signal parameter validation.
    
    Attributes:
        valid: Whether parameters are valid
        errors: List of validation error messages (empty if valid)
    """
    valid: bool
    errors: List[str]


@dataclass
class SearchSignalsResponse:
    """
    Response from signal search.
    
    Attributes:
        signals: List of matching signal dictionaries
        total: Total number of matching signals
        limit: Maximum number of results requested
        offset: Pagination offset
        search_type: Type of search performed ("name", "params", or "keywords")
    """
    signals: List[Dict[str, Any]]
    total: int
    limit: int
    offset: int
    search_type: str

