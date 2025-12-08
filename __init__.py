"""
RossiCorp MCP Server

Model Context Protocol server exposing RossiCorp's knowledge base and capabilities
to AI assistants (Copilot, Continue.dev, OpenWebUI).

Provides tools for:
- Cross-conversation memory and learning
- Tool discovery and registry
- Historical pattern search
- Conversation capture and auto-learning
- Semantic search across all projects
"""

from .server import create_mcp_server, run_mcp_server

__all__ = ["create_mcp_server", "run_mcp_server"]
