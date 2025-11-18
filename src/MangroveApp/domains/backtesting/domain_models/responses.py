from dataclasses import dataclass
from typing import Dict, List, Optional, Any


@dataclass
class BacktestResult:
    """Result model for backtesting endpoint"""
    success: bool
    metrics: Dict[str, Any]
    error: Optional[str] = None
    execution_time_seconds: Optional[float] = None
    trade_count: Optional[int] = None
    strategy_names: Optional[List[str]] = None
