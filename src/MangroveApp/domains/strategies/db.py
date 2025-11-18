"""
Strategy Data Layer Module

This module encapsulates all database operations for strategy domain.
It provides a clean separation between business logic (services.py) and data access (db.py).

Architecture:
  - StrategyEntity: Domain entity (plain Python class)
  - StrategyDataLayer: Data access layer handling CRUD operations
  
Uses raw SQL + psycopg2 (same pattern as ai_copilot domain).

Usage:
  from MangroveApp.domains.strategy.db import StrategyDataLayer
  
  layer = StrategyDataLayer()
  strategy = layer.create_strategy(user_id, org_id, name, asset, rules)
  strategy = layer.get_by_id(strategy_id, user_id, org_id)
  strategy = layer.list_by_user(user_id, org_id)
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
import json
import psycopg2
import psycopg2.extras

from MangroveApp.utils.utils import Utils
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.db_exceptions import map_psycopg2_exception

logger = get_structured_logger(__name__)


# ============================================================================
# ENTITY MODEL - Domain object
# ============================================================================

class StrategyEntity:
    """
    Entity model for a Strategy record.
    Plain Python class representing a strategy (not a database tuple).
    """
    
    def __init__(
        self,
        id: str,
        name: str,
        user_id: str,
        org_id: str,
        asset: str,
        rules: Dict[str, Any],
        created_at: datetime,
    ):
        self.id = id
        self.name = name
        self.user_id = user_id
        self.org_id = org_id
        self.asset = asset
        self.rules = rules
        self.created_at = created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entity to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "user_id": self.user_id,
            "org_id": self.org_id,
            "asset": self.asset,
            "rules": self.rules,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
        }


# ============================================================================
# DATA LAYER - Database access
# ============================================================================

class StrategyDataLayer:
    """Data access layer for strategy using raw SQL + psycopg2."""
    
    def create_strategy(
        self,
        user_id: str,
        org_id: str,
        name: str,
        asset: str,
        rules: Dict[str, Any],
    ) -> StrategyEntity:
        """
        Create new strategy in database.
        
        Args:
            user_id: User ID (owner)
            org_id: Organization ID
            name: Strategy name (unique per user/org)
            asset: Asset symbol
            rules: Entry/exit rules (JSON)
            
        Returns:
            StrategyEntity with id and created_at populated
            
        Raises:
            Exception: If strategy already exists or database error
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            
            # Check for duplicate
            cur.execute(
                """
                SELECT id FROM strategy 
                WHERE user_id = %s::uuid AND org_id = %s::uuid AND name = %s
                """,
                (str(user_id), str(org_id), name)
            )
            
            if cur.fetchone():
                raise ValueError(f"Strategy '{name}' already exists for this user/org")
            
            # Insert new strategy
            cur.execute(
                """
                INSERT INTO strategy (user_id, org_id, name, asset, rules, created_at)
                VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s)
                RETURNING id, created_at
                """,
                (str(user_id), str(org_id), name, asset, json.dumps(rules), datetime.utcnow())
            )
            
            result = cur.fetchone()
            strategy_id, created_at = result
            conn.commit()
            
            logger.info(f"Strategy created: {name} (ID: {strategy_id}) for user {user_id}")
            
            return StrategyEntity(
                id=strategy_id,
                name=name,
                user_id=user_id,
                org_id=org_id,
                asset=asset,
                rules=rules,
                created_at=created_at
            )
                
        except Exception as e:
            conn.rollback()
            logger.error(f"Error creating strategy: {e}")
            # Map psycopg2 exceptions to database exceptions
            if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                raise map_psycopg2_exception(e, "creating strategy")
            raise
        finally:
            cur.close()
            conn.close()
    
    def get_by_id(self, strategy_id: str, user_id: str, org_id: str) -> Optional[StrategyEntity]:
        """
        Get strategy by ID (scoped to user/org).
        
        Args:
            strategy_id: Strategy ID
            user_id: User ID for scoping
            org_id: Organization ID for scoping
            
        Returns:
            StrategyEntity or None if not found
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            
            cur.execute(
                """
                SELECT id, name, user_id, org_id, asset, rules, created_at
                FROM strategy
                WHERE id = %s::uuid AND user_id = %s::uuid AND org_id = %s::uuid
                """,
                (str(strategy_id), str(user_id), str(org_id))
            )
            
            row = cur.fetchone()
            
            if not row:
                logger.debug(f"Strategy {strategy_id} not found for user {user_id}")
                return None
            
            return self._row_to_entity(row)
                
        finally:
            cur.close()
            conn.close()
    
    def get_by_name(self, name: str, user_id: str, org_id: str) -> Optional[StrategyEntity]:
        """
        Get strategy by name (scoped to user/org).
        
        Args:
            name: Strategy name
            user_id: User ID for scoping
            org_id: Organization ID for scoping
            
        Returns:
            StrategyEntity or None if not found
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            
            cur.execute(
                """
                SELECT id, name, user_id, org_id, asset, rules, created_at
                FROM strategy
                WHERE name = %s AND user_id = %s::uuid AND org_id = %s::uuid
                """,
                (name, str(user_id), str(org_id))
            )
            
            row = cur.fetchone()
            
            if not row:
                return None
            
            return self._row_to_entity(row)
                
        finally:
            cur.close()
            conn.close()
    
    def list_by_user(self, user_id: str, org_id: str, skip: int = 0, limit: int = 100) -> List[StrategyEntity]:
        """
        List all strategy for a user/org.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            skip: Number of records to skip (pagination)
            limit: Maximum number of records to return
            
        Returns:
            List of StrategyEntity objects
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            
            cur.execute(
                """
                SELECT id, name, user_id, org_id, asset, rules, created_at
                FROM strategy
                WHERE user_id = %s::uuid AND org_id = %s::uuid
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (str(user_id), str(org_id), limit, skip)
            )
            
            rows = cur.fetchall()
            logger.debug(f"Listed {len(rows)} strategy for user {user_id}")
            
            return [self._row_to_entity(row) for row in rows]
                
        finally:
            cur.close()
            conn.close()
    
    def search_by_asset(self, user_id: str, org_id: str, asset: str) -> List[StrategyEntity]:
        """
        Search strategy by asset (scoped to user/org).
        
        Args:
            user_id: User ID for scoping
            org_id: Organization ID for scoping
            asset: Asset symbol to search for
            
        Returns:
            List of matching StrategyEntity objects
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            
            cur.execute(
                """
                SELECT id, name, user_id, org_id, asset, rules, created_at
                FROM strategy
                WHERE user_id = %s::uuid AND org_id = %s::uuid AND asset = %s
                ORDER BY created_at DESC
                """,
                (str(user_id), str(org_id), asset)
            )
            
            rows = cur.fetchall()
            return [self._row_to_entity(row) for row in rows]
                
        finally:
            cur.close()
            conn.close()
    
    def delete(self, strategy_id: str, user_id: str, org_id: str) -> bool:
        """
        Delete a strategy (scoped to user/org for security).
        
        Args:
            strategy_id: Strategy ID to delete
            user_id: User ID for scoping
            org_id: Organization ID for scoping
            
        Returns:
            True if deleted, False if not found
        """
        conn = Utils.db_connect()
        try:
            cur = conn.cursor()
            
            cur.execute(
                """
                DELETE FROM strategy
                WHERE id = %s::uuid AND user_id = %s::uuid AND org_id = %s::uuid
                """,
                (str(strategy_id), str(user_id), str(org_id))
            )
            
            deleted = cur.rowcount > 0
            conn.commit()
            
            if deleted:
                logger.info(f"Strategy deleted: {strategy_id}")
            else:
                logger.debug(f"Strategy not found for deletion: {strategy_id}")
            
            return deleted
                
        except Exception as e:
            conn.rollback()
            logger.error(f"Error deleting strategy {strategy_id}: {e}")
            # Map psycopg2 exceptions to database exceptions
            if hasattr(e, '__module__') and 'psycopg2' in e.__module__:
                raise map_psycopg2_exception(e, "deleting strategy")
            raise
        finally:
            cur.close()
            conn.close()
    
    def _row_to_entity(self, row: Dict) -> StrategyEntity:
        """Convert a database row (dict) to StrategyEntity."""
        # Parse rules JSON if it's a string
        rules = row['rules']
        if isinstance(rules, str):
            rules = json.loads(rules)
        
        return StrategyEntity(
            id=str(row['id']),
            name=row['name'],
            user_id=row['user_id'],
            org_id=row['org_id'],
            asset=row['asset'],
            rules=rules,
            created_at=row['created_at']
        )
