"""
MCP (Model Context Protocol) package for AI Copilot.

This package contains the MCP client implementation and tool loading utilities
for integrating with OpenAI Assistant API and function calling.
"""

from .mcp_client import MCPClient
from .tool_loader import ToolLoader

__all__ = ['MCPClient', 'ToolLoader']

