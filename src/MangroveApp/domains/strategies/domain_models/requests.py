from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class CreateStrategyRequest:
    """Request to create new strategy."""
    name: str
    org_id: str
    asset: str
    rules: Dict[str, Any]


@dataclass
class StrategyRequest:
    """Legacy request model for strategy operations"""
    name: str
    asset: str
    exchange: str
    rules: Dict[str, Any]
    stop_loss_pct: float = 0.02
    reward_factor: float = 2.0
    source_type: str = "local"
    source_config: Dict[str, Any] = field(default_factory=dict)
    user_id: Optional[str] = None
    
    def __post_init__(self):
        if self.source_config is None:
            self.source_config = {}
