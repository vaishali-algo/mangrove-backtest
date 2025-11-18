from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class StrategyDetailResponse:
    """Response with full strategy details."""
    id: int
    name: str
    user_id: str
    org_id: str
    asset: str
    rules: Dict[str, Any]
    created_at: str


@dataclass
class StrategyListResponse:
    """Response for strategy in list view (minimal)."""
    id: int
    name: str
    asset: str
    created_at: str


@dataclass
class StrategyResponse:
    """Legacy response model for strategy operations"""
    name: str
    asset: str
    exchange: str
    rules: Dict[str, Any]
    stop_loss_pct: float
    reward_factor: float
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    source_type: str = "local"
    user_id: Optional[str] = None
