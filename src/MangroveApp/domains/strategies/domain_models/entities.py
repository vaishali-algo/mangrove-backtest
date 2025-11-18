from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime


@dataclass
class StrategyEntity:
    """Strategy entity for database persistence."""
    name: str
    user_id: str
    org_id: str
    asset: str
    rules: Dict[str, Any]
    id: Optional[int] = None
    created_at: Optional[datetime] = None


@dataclass
class StrategySource:
    """Configuration for remote strategy loading"""
    source_type: str  # "remote_api", "s3", "github", "local"
    source_config: Dict[str, Any]  # Source-specific configuration
    strategy_names: Optional[List[str]] = None  # Specific strategies to load
