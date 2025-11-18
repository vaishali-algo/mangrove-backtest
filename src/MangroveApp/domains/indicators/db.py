"""
Signal Bank Data Layer Module

Encapsulates all database operations for the signal bank domain.
Provides clean separation between business logic (services.py) and data access (db.py).

Uses raw SQL + psycopg2 (same pattern as ai_copilot and strategies domains).
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
import json
import psycopg2

from .domain_models.entities import Signal
from .exceptions import (
    SignalNotFoundError,
    DuplicateSignalError,
    InvalidSignalError,
)
from MangroveApp.utils.structured_logger import get_structured_logger
from MangroveApp.utils.db_exceptions import map_psycopg2_exception
from MangroveApp.utils.utils import Utils

logger = get_structured_logger(__name__)


class SignalDataLayer:
    """
    Data access layer for signal bank operations.

    Handles all CRUD operations for signals, including:
    - Creating and retrieving signals
    - Searching and listing signals
    - Loading all signals for in-memory metadata
    """

    def create_signal(
        self,
        name: str,
        code: str,
        params: Dict[str, Any],
        description: str,
    ) -> Signal:
        """
        Create a new signal in the signal bank.

        Args:
            name: Signal name (must be unique, lowercase)
            code: Python function code
            params: Parameter definitions (dict)
            description: Signal description

        Returns:
            Created Signal entity

        Raises:
            InvalidSignalError: If signal data is invalid
            DuplicateSignalError: If signal name already exists
            Exception: Database connection errors
        """
        logger.info(
            "Creating signal",
            extra={"signal_name": name}
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            # Normalize name to lowercase
            name_lower = name.lower().strip()

            # Insert signal
            cursor.execute(
                """
                INSERT INTO signals (
                    name, code, params, description, usage_count
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, name, code, params, description, usage_count, created_at
                """,
                (
                    name_lower,
                    code,
                    json.dumps(params) if params else "{}",
                    description,
                    0,
                ),
            )

            row = cursor.fetchone()
            conn.commit()

            if not row:
                raise InvalidSignalError("Failed to create signal")

            signal = Signal.from_db_row(row)
            logger.info("Signal created successfully", extra={"signal_id": signal.id})
            return signal

        except psycopg2.IntegrityError as e:
            if conn:
                conn.rollback()
            if "unique constraint" in str(e).lower():
                logger.warning(
                    "Duplicate signal name",
                    extra={"signal_name": name_lower},
                )
                raise DuplicateSignalError(
                    f"Signal '{name}' already exists"
                )
            raise map_psycopg2_exception(e)
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error creating signal", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_signal_by_name(self, name: str) -> Signal:
        """
        Retrieve a signal by name.

        Args:
            name: Signal name (case-insensitive)

        Returns:
            Signal entity

        Raises:
            SignalNotFoundError: If signal not found
            Exception: Database connection errors
        """
        logger.info(
            "Retrieving signal by name",
            extra={"signal_name": name},
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, name, code, params, description, usage_count, created_at
                FROM signals
                WHERE LOWER(name) = LOWER(%s)
                """,
                (name,),
            )

            row = cursor.fetchone()
            conn.commit()

            if not row:
                logger.warning(
                    "Signal not found",
                    extra={"signal_name": name},
                )
                raise SignalNotFoundError(f"Signal '{name}' not found")

            signal = Signal.from_db_row(row)
            return signal

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error retrieving signal", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_signal_by_id(self, signal_id: str) -> Signal:
        """
        Retrieve a signal by ID.

        Args:
            signal_id: Signal ID (UUID)

        Returns:
            Signal entity

        Raises:
            SignalNotFoundError: If signal not found
            Exception: Database connection errors
        """
        logger.info(
            "Retrieving signal by ID",
            extra={"signal_id": signal_id},
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, name, code, params, description, usage_count, created_at
                FROM signals
                WHERE id = %s::uuid
                """,
                (signal_id,),
            )

            row = cursor.fetchone()
            conn.commit()

            if not row:
                logger.warning(
                    "Signal not found",
                    extra={"signal_id": signal_id},
                )
                raise SignalNotFoundError(f"Signal with ID '{signal_id}' not found")

            signal = Signal.from_db_row(row)
            return signal

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error retrieving signal", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def list_signals(
        self, limit: int = 50, offset: int = 0
    ) -> Dict[str, Any]:
        """
        List all signals (paginated).

        Args:
            limit: Maximum number of signals to return
            offset: Pagination offset

        Returns:
            Dict with 'signals' list and 'total' count

        Raises:
            Exception: Database connection errors
        """
        logger.info(
            "Listing signals",
            extra={"limit": limit, "offset": offset},
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            # Get total count
            cursor.execute("SELECT COUNT(*) as total FROM signals")
            total = cursor.fetchone()[0]

            # Get paginated results
            cursor.execute(
                """
                SELECT id, name, code, params, description, usage_count, created_at
                FROM signals
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (limit, offset),
            )

            rows = cursor.fetchall()
            conn.commit()

            signals = [Signal.from_db_row(row) for row in rows]
            return {
                "signals": signals,
                "total": total,
                "limit": limit,
                "offset": offset,
            }

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error listing signals", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def search_signals(
        self,
        query: str,
        search_type: str = "name",
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Search signals by name, params, or keywords.

        Args:
            query: Search query
            search_type: Type of search ('name', 'params', 'keywords')
            limit: Maximum results
            offset: Pagination offset

        Returns:
            Dict with 'signals' list and 'total' count

        Raises:
            Exception: Database connection errors
        """
        logger.info(
            "Searching signals",
            extra={
                "search_type": search_type,
                "query": query,
                "limit": limit,
            },
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            if search_type == "name":
                # Exact match (case-insensitive)
                where_clause = "WHERE LOWER(name) = LOWER(%s)"
                params = (query,)
            elif search_type == "params":
                # Search in params keys (fuzzy match)
                where_clause = "WHERE params::text ILIKE %s"
                params = (f"%{query}%",)
            elif search_type == "keywords":
                # Search in description (contains match)
                where_clause = "WHERE (LOWER(description) ILIKE %s OR LOWER(name) ILIKE %s)"
                params = (f"%{query.lower()}%", f"%{query.lower()}%")
            else:
                where_clause = ""
                params = ()

            # Get total count
            cursor.execute(
                f"""
                SELECT COUNT(*) as total
                FROM signals
                {where_clause}
                """,
                params,
            )
            total = cursor.fetchone()[0]

            # Get paginated results
            cursor.execute(
                f"""
                SELECT id, name, code, params, description, usage_count, created_at
                FROM signals
                {where_clause}
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                params + (limit, offset),
            )

            rows = cursor.fetchall()
            conn.commit()

            signals = [Signal.from_db_row(row) for row in rows]
            return {
                "signals": signals,
                "total": total,
                "limit": limit,
                "offset": offset,
                "search_type": search_type,
            }

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error searching signals", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def delete_signal(self, signal_id: str) -> bool:
        """
        Hard delete a signal.

        Args:
            signal_id: Signal ID (UUID)

        Returns:
            True if deleted, False if not found

        Raises:
            Exception: Database errors
        """
        logger.info(
            "Deleting signal",
            extra={"signal_id": signal_id},
        )

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            cursor.execute(
                """
                DELETE FROM signals
                WHERE id = %s::uuid
                """,
                (signal_id,),
            )

            deleted = cursor.rowcount > 0
            conn.commit()

            if deleted:
                logger.info("Signal deleted", extra={"signal_id": signal_id})
            else:
                logger.warning("Signal not found for deletion", extra={"signal_id": signal_id})

            return deleted

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error deleting signal", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def load_all_signals(self) -> List[Signal]:
        """
        Load all signals from database.

        Returns:
            List of all Signal entities

        Raises:
            Exception: Database connection errors
        """
        logger.info("Loading all signals from database")

        conn = None
        cursor = None
        try:
            conn = Utils.db_connect()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT id, name, code, params, description, usage_count, created_at
                FROM signals
                ORDER BY name
                """
            )

            rows = cursor.fetchall()
            conn.commit()

            signals = [Signal.from_db_row(row) for row in rows]
            logger.info(f"Loaded {len(signals)} signals from database")
            return signals

        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error("Database error loading signals", extra={"error": str(e)})
            raise map_psycopg2_exception(e)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

