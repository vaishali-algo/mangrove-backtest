"""
Tool specification loader for MCP client.

This module provides utilities for loading, validating, and formatting tool
specifications from tool_spec.json for use with the OpenAI Assistant API.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional


class ToolLoader:
    """
    Loads and validates tool specifications from tool_spec.json.
    
    Provides methods to load tool definitions, validate their structure,
    and format them for the OpenAI Assistant API.
    """
    
    def __init__(self, logger: logging.Logger):
        """
        Initialize tool loader with logger.
        
        Args:
            logger: Logger instance for operation tracking
        """
        self.logger = logger
        self.tool_specs: Dict[str, Dict] = {}
        self._load_specifications()
    
    def _load_specifications(self) -> None:
        """
        Load tool specifications from tool_spec.json.
        
        Raises:
            FileNotFoundError: If tool_spec.json is not found
            json.JSONDecodeError: If tool_spec.json contains invalid JSON
        """
        import os
        agentic_dir = os.getenv(
            "AGENTIC_DIR_PATH",
            str(Path(__file__).parent.parent / "agentic")
        )
        tool_spec_path = Path(agentic_dir) / "tool_spec.json"
        
        try:
            with open(tool_spec_path, 'r') as f:
                self.tool_specs = json.load(f)
            self.logger.info(f"Loaded {len(self.tool_specs)} tool specifications")
        except FileNotFoundError:
            self.logger.error(f"Tool specification file not found: {tool_spec_path}")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in tool specification file: {e}")
            raise
    
    def get_tool_spec(self, function_name: str) -> Optional[Dict[str, Any]]:
        """
        Get tool specification for a specific function.
        
        Args:
            function_name: Name of the function/tool
            
        Returns:
            Tool specification dictionary or None if not found
        """
        return self.tool_specs.get(function_name)
    
    def get_all_tool_specs(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all tool specifications.
        
        Returns:
            Dictionary containing all tool specifications
        """
        return self.tool_specs.copy()
    
    def validate_tool_spec(self, function_name: str) -> bool:
        """
        Validate that a tool specification has required fields.
        
        Args:
            function_name: Name of the function to validate
            
        Returns:
            True if specification is valid, False otherwise
        """
        spec = self.tool_specs.get(function_name)
        if not spec:
            self.logger.warning(f"Tool specification not found: {function_name}")
            return False
        
        required_fields = ["description", "parameters"]
        for field in required_fields:
            if field not in spec:
                self.logger.warning(f"Tool specification missing required field '{field}': {function_name}")
                return False
        
        return True
    
    def format_for_openai(self, function_name: str) -> Optional[Dict[str, Any]]:
        """
        Format tool specification for OpenAI Assistant API.
        
        Args:
            function_name: Name of the function to format
            
        Returns:
            Formatted tool specification for OpenAI API or None if not found
        """
        spec = self.get_tool_spec(function_name)
        if not spec:
            return None
        
        return {
            "type": "function",
            "function": {
                "name": function_name,
                "description": spec.get("description", ""),
                "parameters": spec.get("parameters", {})
            }
        }
    
    def get_available_functions(self) -> List[str]:
        """
        Get list of available function names.
        
        Returns:
            List of available function names
        """
        return list(self.tool_specs.keys())
    
    def reload_specifications(self) -> None:
        """
        Reload tool specifications from file.
        
        Useful for development when specifications might change.
        """
        self.logger.info("Reloading tool specifications")
        self._load_specifications()

