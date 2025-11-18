"""Service layer for strategies domain."""

from typing import Dict, List, Optional, Any
from datetime import datetime
from MangroveApp.domains.strategies.db import StrategyDataLayer
from MangroveApp.domains.strategies.domain_models import (
    CreateStrategyRequest,
    StrategyDetailResponse,
    StrategyListResponse,
)
from MangroveApp.utils.structured_logger import get_structured_logger

logger = get_structured_logger(__name__)
layer = StrategyDataLayer()


def create_strategy(user_id: str, request: CreateStrategyRequest) -> StrategyDetailResponse:
    """Create new strategy in database.
    
    Args:
        user_id: User ID (from auth context)
        request: CreateStrategyRequest with name, org_id, asset, rules
        
    Returns:
        StrategyDetailResponse with created strategy
        
    Raises:
        ValueError: If validation fails
    """
    try:
        if not request.name or not request.rules:
            raise ValueError("Name and rules are required")
        
        # Save to database
        created = layer.create_strategy(
            user_id=user_id,
            org_id=request.org_id,
            name=request.name,
            asset=request.asset,
            rules=request.rules
        )
        logger.info(f"Strategy created: {created.name} (ID: {created.id})")
        
        return StrategyDetailResponse(
            id=created.id,
            name=created.name,
            user_id=created.user_id,
            org_id=created.org_id,
            asset=created.asset,
            rules=created.rules,
            created_at=created.created_at.isoformat() if created.created_at else None
        )
        
    except Exception as e:
        logger.error(f"Failed to create strategy: {e}", exc_info=True)
        raise


def get_strategy(user_id: str, org_id: str, strategy_id: int) -> StrategyDetailResponse:
    """Get strategy by ID.
    
    Args:
        user_id: User ID for scoping
        org_id: Organization ID for scoping
        strategy_id: Strategy ID
        
    Returns:
        StrategyDetailResponse
        
    Raises:
        ValueError: If strategy not found
    """
    try:
        entity = layer.get_by_id(strategy_id, user_id, org_id)
        if not entity:
            raise ValueError(f"Strategy {strategy_id} not found")
        
        logger.info(f"Strategy retrieved: {entity.name}")
        
        return StrategyDetailResponse(
            id=entity.id,
            name=entity.name,
            user_id=entity.user_id,
            org_id=entity.org_id,
            asset=entity.asset,
            rules=entity.rules,
            created_at=entity.created_at.isoformat() if entity.created_at else None
        )
        
    except Exception as e:
        logger.error(f"Failed to get strategy: {e}", exc_info=True)
        raise


def list_strategies(user_id: str, org_id: str, skip: int = 0, limit: int = 100) -> List[StrategyListResponse]:
    """List all strategies for user/org.
    
    Args:
        user_id: User ID
        org_id: Organization ID
        skip: Pagination skip
        limit: Pagination limit
        
    Returns:
        List of StrategyListResponse
    """
    try:
        entities = layer.list_by_user(user_id, org_id, skip=skip, limit=limit)
        logger.info(f"Listed {len(entities)} strategies")
        
        return [
            StrategyListResponse(
                id=e.id,
                name=e.name,
                asset=e.asset,
                created_at=e.created_at.isoformat() if e.created_at else None
            )
            for e in entities
        ]
        
    except Exception as e:
        logger.error(f"Failed to list strategies: {e}", exc_info=True)
        raise


def search_strategies_by_asset(user_id: str, org_id: str, asset: str) -> List[StrategyListResponse]:
    """Search strategies by asset.
    
    Args:
        user_id: User ID
        org_id: Organization ID
        asset: Asset symbol
        
    Returns:
        List of StrategyListResponse matching asset
    """
    try:
        entities = layer.search_by_asset(user_id, org_id, asset)
        logger.info(f"Found {len(entities)} strategies for asset {asset}")
        
        return [
            StrategyListResponse(
                id=e.id,
                name=e.name,
                asset=e.asset,
                created_at=e.created_at.isoformat() if e.created_at else None
            )
            for e in entities
        ]
        
    except Exception as e:
        logger.error(f"Failed to search strategies: {e}", exc_info=True)
        raise


def delete_strategy(user_id: str, org_id: str, strategy_id: int) -> bool:
    """Delete strategy.
    
    Args:
        user_id: User ID for ownership verification
        org_id: Organization ID for ownership verification
        strategy_id: Strategy ID to delete
        
    Returns:
        True if deleted, False if not found
    """
    try:
        success = layer.delete(strategy_id, user_id, org_id)
        if success:
            logger.info(f"Strategy {strategy_id} deleted")
        else:
            logger.warning(f"Strategy {strategy_id} not found for deletion")
        return success
        
    except Exception as e:
        logger.error(f"Failed to delete strategy: {e}", exc_info=True)
        raise
