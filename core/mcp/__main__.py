"""
MCP Server entry point for module execution.

Allows running as: python -m core.mcp
"""

from core.mcp.server import run_mcp_server
import asyncio

if __name__ == "__main__":
    asyncio.run(run_mcp_server())
