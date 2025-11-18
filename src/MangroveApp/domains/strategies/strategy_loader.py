from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import json
import os
import requests
import importlib.util
import re
import sys
from MangroveApp.domains.strategies.domain_models import StrategySource
from MangroveApp.domains.strategies.strategy import Strategy


def _sanitize_module_name(name: str) -> str:
    # Replace invalid identifier chars with underscores
    name = re.sub(r"[^0-9a-zA-Z_]", "_", name)
    # Modules can't start with a digit
    if name and name[0].isdigit():
        name = "_" + name
    return name


def load_sidecar_module(dir_path: str, base_name: str):
    py_path = os.path.join(dir_path, f"{base_name}.py")
    if not os.path.isfile(py_path):
        return None

    module_name = "ud_" + _sanitize_module_name(base_name)

    # If already loaded, return it (prevents executing the file twice)
    if module_name in sys.modules:
        return sys.modules[module_name]

    spec = importlib.util.spec_from_file_location(module_name, py_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot create import spec for {py_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)  # Executes the file; decorators run here
    return module


class StrategyLoader(ABC):
    """Abstract base class for strategy loading"""
    
    @abstractmethod
    def load_strategies(self, source: StrategySource, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Strategy]:
        """
        Load strategies from a remote source
        
        Args:
            source: StrategySource configuration
            user_context: User-specific context (user_id, permissions, etc.)
            
        Returns:
            Dictionary of strategy_name -> Strategy object
        """
        pass


class LocalStrategyLoader(StrategyLoader):
    """Load strategies from local filesystem (backwards compatibility)"""
    
    def load_strategies(self, source: StrategySource, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Strategy]:
        strategy_dir = source.source_config.get("path", ".")
        strategies = {}
        
        if not os.path.isdir(strategy_dir):
            raise FileNotFoundError(f"Strategy directory does not exist: {strategy_dir}")
        
        for fname in os.listdir(strategy_dir):
            if fname.endswith(".json"):
                base = os.path.splitext(fname)[0]
                with open(os.path.join(strategy_dir, fname), "r") as f:
                    config = json.load(f)
                    strategies[config["name"]] = Strategy(config=config)
                    # Load sidecar module to register custom functions (same as main.py)
                    load_sidecar_module(strategy_dir, base)
        
        return strategies


class RemoteAPIStrategyLoader(StrategyLoader):
    """Load strategies from remote API endpoint"""
    
    def load_strategies(self, source: StrategySource, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Strategy]:
        api_url = source.source_config.get("url")
        api_key = source.source_config.get("api_key")
        user_id = user_context.get("user_id") if user_context else None
        
        if not api_url:
            raise ValueError("Remote API URL not provided")
        
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        
        # Build request payload
        payload = {}
        if user_id:
            payload["user_id"] = user_id
        if source.strategy_names:
            payload["strategy_names"] = source.strategy_names
        
        try:
            response = requests.get(api_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            
            strategies_data = response.json()
            strategies = {}
            
            for strategy_config in strategies_data:
                if isinstance(strategy_config, dict) and "name" in strategy_config:
                    strategies[strategy_config["name"]] = Strategy(config=strategy_config)
            
            return strategies
            
        except requests.RequestException as e:
            raise RuntimeError(f"Failed to load strategies from remote API: {e}")


class S3StrategyLoader(StrategyLoader):
    """Load strategies from S3 bucket"""
    
    def load_strategies(self, source: StrategySource, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Strategy]:
        # This would require boto3 and proper AWS credentials
        # For now, raise NotImplementedError
        raise NotImplementedError("S3 strategy loading not yet implemented")


class GitHubStrategyLoader(StrategyLoader):
    """Load strategies from GitHub repository"""
    
    def load_strategies(self, source: StrategySource, user_context: Optional[Dict[str, Any]] = None) -> Dict[str, Strategy]:
        repo_url = source.source_config.get("repo_url")
        token = source.source_config.get("token")
        path = source.source_config.get("path", "strategies/")
        
        if not repo_url:
            raise ValueError("GitHub repository URL not provided")
        
        # Convert GitHub URL to API URL
        if "github.com" in repo_url:
            api_url = repo_url.replace("github.com", "api.github.com/repos")
            if not api_url.endswith("/contents"):
                api_url += "/contents"
            api_url += f"/{path}"
        
        headers = {"Accept": "application/vnd.github.v3+json"}
        if token:
            headers["Authorization"] = f"token {token}"
        
        try:
            response = requests.get(api_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            files = response.json()
            strategies = {}
            
            for file_info in files:
                if file_info.get("name", "").endswith(".json"):
                    # Download file content
                    file_response = requests.get(file_info["download_url"], timeout=30)
                    file_response.raise_for_status()
                    
                    strategy_config = file_response.json()
                    strategies[strategy_config["name"]] = Strategy(config=strategy_config)
            
            return strategies
            
        except requests.RequestException as e:
            raise RuntimeError(f"Failed to load strategies from GitHub: {e}")


class StrategyLoaderFactory:
    """Factory for creating strategy loaders"""
    
    _loaders = {
        "local": LocalStrategyLoader,
        "remote_api": RemoteAPIStrategyLoader,
        "s3": S3StrategyLoader,
        "github": GitHubStrategyLoader,
    }
    
    @classmethod
    def create_loader(cls, source_type: str) -> StrategyLoader:
        """Create a strategy loader for the given source type"""
        if source_type not in cls._loaders:
            raise ValueError(f"Unknown strategy source type: {source_type}")
        
        return cls._loaders[source_type]()
    
    @classmethod
    def register_loader(cls, source_type: str, loader_class: type):
        """Register a custom strategy loader"""
        cls._loaders[source_type] = loader_class
