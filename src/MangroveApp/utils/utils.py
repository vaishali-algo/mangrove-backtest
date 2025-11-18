# src/MangroveApp/utils/utils.py

from pathlib import Path
import json
import os
import time
from typing import Dict

import pandas as pd
import psycopg2
from google.cloud import secretmanager

from MangroveApp.utils.db_exceptions import map_psycopg2_exception, ConnectionError


class Utils:
    @staticmethod
    def get_google_secret(project="GCP_PROJECT", secret="OPENAI_KEY"):
        # Get project ID and secret name from env vars
        project_id = os.getenv(project)
        secret_id = os.getenv(secret)

        if not project_id or not secret_id:
            raise ValueError("GCP_PROJECT or SECRET_NAME is not set in the .env file.")

        # Initialize the Secret Manager client
        client = secretmanager.SecretManagerServiceClient()

        # Build the resource name of the secret version
        secret_name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"

        # Access the secret version
        return client.access_secret_version(request={"name": secret_name})

    @staticmethod
    def db_connect(max_retries: int = 3, retry_delay: float = 1.0):
        """
        Create a psycopg2 connection using DB_* environment variables.
        
        Includes retry logic with exponential backoff for transient connection failures.
        Maps psycopg2 exceptions to MangroveApp database exceptions for better error handling.
        
        Args:
            max_retries: Maximum number of connection attempts (default: 3)
            retry_delay: Initial delay between retries in seconds (default: 1.0)
                        Delay doubles with each retry (exponential backoff)
        
        Returns:
            psycopg2 connection object
            
        Raises:
            ValueError: If required environment variables are missing
            ConnectionError: If connection fails after all retries
            
        Example:
            conn = Utils.db_connect()
            try:
                cur = conn.cursor()
                cur.execute("SELECT * FROM users")
                ...
            finally:
                conn.close()
        """
        # Validate required environment variables
        host = os.getenv("DB_HOST")
        port = os.getenv("DB_PORT", "5432")
        name = os.getenv("DB_NAME")
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        sslmode = os.getenv("DB_SSLMODE")

        missing = [env for env, value in {
            "DB_HOST": host,
            "DB_NAME": name,
            "DB_USER": user,
        }.items() if not value]
        if missing:
            raise ValueError(f"Missing required database environment variables: {', '.join(missing)}")

        conn_args = {
            "host": host,
            "port": port,
            "dbname": name,
            "user": user,
        }
        if password:
            conn_args["password"] = password
        if sslmode:
            conn_args["sslmode"] = sslmode

        # Attempt connection with retries
        last_exception = None
        for attempt in range(max_retries):
            try:
                conn = psycopg2.connect(**conn_args)
                
                # Validate connection with a simple query
                try:
                    with conn.cursor() as cur:
                        cur.execute("SELECT 1")
                        cur.fetchone()
                except Exception as e:
                    conn.close()
                    raise map_psycopg2_exception(e, "validating database connection")
                
                return conn
                
            except psycopg2.OperationalError as e:
                last_exception = e
                
                # Don't retry on authentication/authorization errors
                error_msg = str(e).lower()
                if any(keyword in error_msg for keyword in ["password", "authentication", "permission"]):
                    raise map_psycopg2_exception(e, "connecting to database")
                
                # Calculate backoff delay (exponential)
                if attempt < max_retries - 1:
                    backoff = retry_delay * (2 ** attempt)
                    time.sleep(backoff)
            
            except Exception as e:
                # For non-operational errors, don't retry
                raise map_psycopg2_exception(e, "connecting to database")
        
        # All retries exhausted
        if last_exception:
            raise map_psycopg2_exception(
                last_exception,
                f"connecting to database after {max_retries} attempts"
            )

    @staticmethod
    def get_default_org() -> Dict[str, str]:
        """Fetch the default organization record (oldest entry)."""
        conn = Utils.db_connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, name FROM organization ORDER BY created_at ASC LIMIT 1;")
            row = cur.fetchone()
            if not row:
                raise ValueError("No organization records found")
            return {"id": row[0], "name": row[1]}
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def get_default_user() -> Dict[str, str]:
        """Fetch the default user (oldest entry) along with org reference."""
        conn = Utils.db_connect()
        cur = conn.cursor()
        try:
            cur.execute(
                """
                SELECT id, name, email, COALESCE(org_id, (
                    SELECT id FROM organization ORDER BY created_at ASC LIMIT 1
                )) AS org_id
                FROM user_tb
                ORDER BY created_at ASC
                LIMIT 1;
                """
            )
            row = cur.fetchone()
            if not row:
                # If there is no user, fall back to org only
                org = Utils.get_default_org()
                raise ValueError("No user records found; seed data is required")
            return {
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "org_id": row[3],
            }
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def find_project_root(start_path: Path = Path(__file__).resolve()) -> Path:
        """
        Automatically find the project root by looking for a known project file.
        Looks for 'pyproject.toml', '.git', or '.env' to determine the project root.
        """
        for parent in start_path.parents:
            if (parent / "pyproject.toml").exists():
                return parent
            if (parent / ".git").exists():
                return parent
            if (parent / ".env").exists():
                return parent
        raise RuntimeError(
            "Project root not found. Please ensure there is a pyproject.toml, .git, or .env file."
        )

    @staticmethod
    def get_project_root() -> Path:
        """
        Return the project root path.
        """
        return Utils.find_project_root()

    @staticmethod
    def get_data_dir() -> Path:
        """
        Return the path to the project's top-level data directory.
        """
        return Utils.get_project_root() / "data"

    @staticmethod
    def get_log_dir() -> Path:
        """
        Return the path to the project's top-level data directory.
        """
        return Utils.get_project_root() / "logs"

    # ----------------------------
    # Generic save/load (text)
    # ----------------------------

    @staticmethod
    def save_data(filename: str, data: str):
        """
        Save string data to the data directory.
        """
        data_dir = Utils.get_data_dir()
        data_dir.mkdir(parents=True, exist_ok=True)
        filepath = data_dir / filename
        with filepath.open("w") as f:
            f.write(data)

    @staticmethod
    def load_data(filename: str) -> str:
        """
        Load string data from the data directory.
        """
        filepath = Utils.get_data_dir() / filename
        if not filepath.exists():
            raise FileNotFoundError(f"{filepath} does not exist.")
        with filepath.open("r") as f:
            return f.read()

    # ----------------------------
    # JSON save/load
    # ----------------------------

    @staticmethod
    def save_json(filename: str, obj: dict):
        """
        Save a dictionary as a JSON file in the data directory.
        """
        data_dir = Utils.get_data_dir()
        data_dir.mkdir(parents=True, exist_ok=True)
        filepath = data_dir / filename
        with filepath.open("w") as f:
            json.dump(obj, f, indent=4)

    @staticmethod
    def load_json(filename: str) -> dict:
        """
        Load a JSON file from the data directory.
        """
        filepath = Utils.get_data_dir() / filename
        if not filepath.exists():
            raise FileNotFoundError(f"{filepath} does not exist.")
        with filepath.open("r") as f:
            return json.load(f)

    # ----------------------------
    # Pandas DataFrame save/load
    # ----------------------------

    @staticmethod
    def save_df(filename: str, df: pd.DataFrame):
        """
        Save a Pandas DataFrame to CSV in the data directory.
        """
        data_dir = Utils.get_data_dir()
        data_dir.mkdir(parents=True, exist_ok=True)
        filepath = data_dir / filename
        df.to_csv(filepath, index=False)

    @staticmethod
    def load_df(filename: str) -> pd.DataFrame:
        """
        Load a Pandas DataFrame from a CSV file.
        
        If filename is relative, assumes it's in the data directory.
        If filename is absolute or exists as-is, uses it directly.
        """
        filepath = Path(filename)
        
        # If absolute path or file exists as-is, use it directly
        if filepath.is_absolute() or filepath.exists():
            if not filepath.exists():
                raise FileNotFoundError(f"{filepath} does not exist.")
            return pd.read_csv(filepath)
        
        # Otherwise, assume it's relative to the data directory
        filepath = Utils.get_data_dir() / filename
        if not filepath.exists():
            raise FileNotFoundError(f"{filepath} does not exist.")
        return pd.read_csv(filepath)

    @staticmethod
    def load_and_prep_data(filename: str, params: dict = None) -> pd.DataFrame:
        """
        Load a Pandas DataFrame from a CSV file in the data directory and adds custom
        """
        df = Utils.load_df(filename)
        df.drop(columns=["Unnamed: 0"], inplace=True)

        df = df[
            ["price_close", "price_open", "price_high", "price_low", "volume_traded"]
        ]

        if params is None:
            params = {"sma_fast": 5, "sma_slow": 20}

        # Precompute custom
        inds = Indicators()
        df = inds.calculate_sma(df, params["sma_fast"])
        df = inds.calculate_sma(df, params["sma_slow"])
        df = inds.calculate_rsi(df)
        df = inds.calculate_macd(df)
        df = inds.calculate_rate_of_change(df)

        # Rename for common column names
        df.rename(
            columns={
                "price_close": "Close",
                "price_open": "Open",
                "price_high": "High",
                "volume_traded": "Volume",
                "price_low": "Low",
            },
            inplace=True,
        )

        df = df[~df["RSI"].isna()]
        df = df[~df["roc"].isna()]
        df = df[~df[f"SMA_{params['sma_fast']}"].isna()]
        df = df[~df[f"SMA_{params['sma_slow']}"].isna()]
        df.reset_index(inplace=True, drop=True)
        return df
