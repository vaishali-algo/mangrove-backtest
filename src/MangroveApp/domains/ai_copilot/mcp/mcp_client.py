"""
Model Context Protocol client for OpenAI Assistant API integration.

This module implements the MCP client that handles function calling and tool
execution based on specifications defined in tool_spec.json. Provides structured
logging for all operations and manages the complete request-response cycle.
"""

from openai import OpenAI
import json
import logging
import time
from typing import Dict, Optional, Any
from pathlib import Path
from MangroveApp.utils.utils import Utils


class MCPClient:
    """
    Model Context Protocol client for OpenAI Assistant API integration.
    
    Handles function calling and tool execution based on specifications
    defined in tool_spec.json. Provides structured logging for all operations
    and manages the complete request-response cycle including tool execution.
    """
    
    def __init__(self, assistant_id: str, logger: logging.Logger):
        """
        Initialize MCP client with OpenAI credentials from Google Secrets.
        
        Args:
            assistant_id: OpenAI Assistant ID for function calling
            logger: Logger instance for operation tracking
        """
        # Get OpenAI API key from Google Secrets
        res = Utils.get_google_secret()
        api_key = res.payload.data.decode("UTF-8")
        self.client = OpenAI(api_key=api_key)
        self.assistant_id = assistant_id
        self.logger = logger
        self.tool_specs = self._load_tool_specs()
    
    def _load_tool_specs(self) -> Dict[str, Dict]:
        """
        Load tool specifications from tool_spec.json.
        
        Returns:
            Dictionary containing tool specifications keyed by function name
            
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
                specs = json.load(f)
            self.logger.info(f"Loaded {len(specs)} tool specifications from {tool_spec_path}")
            return specs
        except FileNotFoundError:
            self.logger.error(f"Tool specification file not found: {tool_spec_path}")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in tool specification file: {e}")
            raise
    
    def call_function(
        self, 
        function_name: str, 
        arguments: Dict[str, Any],
        thread_id: str
    ) -> Dict[str, Any]:
        """
        Call OpenAI Assistant with function/tool calling.
        
        Maps to tool_spec.json definitions and handles the complete
        request-response cycle including tool execution.
        
        Args:
            function_name: Name of function to call (from tool_spec.json)
            arguments: Function arguments as dictionary
            thread_id: OpenAI thread ID for conversation context
            
        Returns:
            Dictionary containing function execution results
            
        Raises:
            ValueError: If function_name is not found in tool specs
            Exception: If API call or tool execution fails
            
        Example:
            >>> result = client.call_function(
            ...     "get_reference_context",
            ...     {"topic": "indicators"},
            ...     "thread_abc123"
            ... )
        """
        self.logger.info(f"MCP call: {function_name} with args: {arguments}")
        
        # Validate function name
        if function_name not in self.tool_specs:
            error_msg = f"Function '{function_name}' not found in tool specifications"
            self.logger.error(error_msg)
            raise ValueError(error_msg)
        
        try:
            # Add message to thread
            message_content = f"Execute function '{function_name}' with arguments: {json.dumps(arguments)}"
            self.client.beta.threads.messages.create(
                thread_id=thread_id,
                role="user",
                content=message_content
            )
            
            # Get tool specification for OpenAI API
            tool_spec = self._get_tool_spec(function_name)
            
            # Run assistant with tool
            run = self.client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=self.assistant_id,
                tools=[tool_spec]
            )
            
            # Wait for completion and handle tool calls
            result = self._wait_for_completion(thread_id, run.id)
            
            self.logger.info(f"MCP call completed: {function_name}")
            return result
            
        except Exception as e:
            self.logger.error(f"MCP call failed: {function_name} - {e}")
            raise
    
    def _get_tool_spec(self, function_name: str) -> Dict[str, Any]:
        """
        Get tool specification formatted for OpenAI API.
        
        Args:
            function_name: Name of the tool/function
            
        Returns:
            Tool specification dictionary formatted for OpenAI API
        """
        spec = self.tool_specs[function_name]
        
        # Format for OpenAI Assistant API
        return {
            "type": "function",
            "function": {
                "name": function_name,
                "description": spec.get("description", ""),
                "parameters": spec.get("parameters", {})
            }
        }
    
    def _wait_for_completion(self, thread_id: str, run_id: str) -> Dict[str, Any]:
        """
        Wait for assistant run completion and extract results.
        
        Args:
            thread_id: OpenAI thread ID
            run_id: OpenAI run ID
            
        Returns:
            Dictionary containing the execution results
            
        Raises:
            Exception: If run fails or times out
        """
        max_wait_time = 60  # seconds
        poll_interval = 1  # seconds
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            run = self.client.beta.threads.runs.retrieve(
                thread_id=thread_id,
                run_id=run_id
            )
            
            if run.status == "completed":
                # Get the latest message from the thread
                messages = self.client.beta.threads.messages.list(
                    thread_id=thread_id,
                    limit=1
                )
                
                if messages.data:
                    message = messages.data[0]
                    # Extract content from the message
                    content = message.content[0].text.value if message.content else ""
                    
                    try:
                        # Try to parse as JSON, fallback to text
                        return json.loads(content)
                    except json.JSONDecodeError:
                        return {"result": content}
                
                return {"result": "Function executed successfully"}
            
            elif run.status == "failed":
                error_msg = f"Assistant run failed: {run.last_error}"
                self.logger.error(error_msg)
                raise Exception(error_msg)
            
            elif run.status in ["requires_action", "cancelled", "expired"]:
                error_msg = f"Assistant run ended with status: {run.status}"
                self.logger.error(error_msg)
                raise Exception(error_msg)
            
            # Wait before next poll
            time.sleep(poll_interval)
        
        # Timeout
        error_msg = f"Assistant run timed out after {max_wait_time} seconds"
        self.logger.error(error_msg)
        raise Exception(error_msg)
    
    def create_thread(self) -> str:
        """
        Create a new OpenAI thread for conversation context.
        
        Returns:
            Thread ID for use in subsequent calls
        """
        thread = self.client.beta.threads.create()
        self.logger.info(f"Created new thread: {thread.id}")
        return thread.id
    
    def get_available_functions(self) -> list:
        """
        Get list of available function names.
        
        Returns:
            List of available function names from tool_spec.json
        """
        return list(self.tool_specs.keys())
