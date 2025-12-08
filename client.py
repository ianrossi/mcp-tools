"""
MCP Client for Agent Tool Use

Allows agents to discover and call MCP tools autonomously.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional
from dataclasses import dataclass


@dataclass
class MCPTool:
    """MCP Tool definition"""
    name: str
    description: str
    input_schema: Dict[str, Any]


class MCPClient:
    """
    Client for agents to interact with MCP server.
    
    Provides programmatic access to MCP tools without requiring
    Continue.dev or manual @rossicorp invocation.
    
    Usage:
        client = MCPClient()
        await client.connect()
        
        # Discover tools
        tools = await client.list_tools()
        
        # Call tool
        result = await client.call_tool("query_rag", {
            "query": "authentication patterns",
            "limit": 5
        })
    """
    
    def __init__(self, server_url: Optional[str] = None):
        """
        Initialize MCP client.
        
        Args:
            server_url: Optional URL if using HTTP transport.
                       If None, uses STDIO via docker exec (default)
        """
        self.server_url = server_url
        self.tools_cache: List[MCPTool] = []
        self._initialized = False
        
    async def connect(self):
        """Initialize connection to MCP server"""
        if self._initialized:
            return
            
        # For now, we'll use direct imports since MCP tools
        # are in the same codebase. In future, this would use
        # actual MCP protocol over STDIO or HTTP.
        from core.rag.service import RAGService
        from core.integrations.gitea_issues_client import GiteaIssuesClient
        
        self.rag = RAGService()
        self.gitea = GiteaIssuesClient()
        self._initialized = True
        
    async def list_tools(self) -> List[MCPTool]:
        """
        List all available MCP tools.
        
        Returns:
            List of MCPTool objects with name, description, schema
        """
        if not self.tools_cache:
            self.tools_cache = [
                MCPTool(
                    name="query_rag",
                    description="Search RAG knowledge base across all conversations and learnings",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Natural language query"},
                            "limit": {"type": "number", "default": 5, "description": "Max results"},
                            "domain": {"type": "string", "default": "all", "description": "RAG domain"}
                        },
                        "required": ["query"]
                    }
                ),
                MCPTool(
                    name="list_gitea_issues",
                    description="List Gitea issues from rossicorp repository",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "state": {"type": "string", "enum": ["open", "closed", "all"], "default": "open"},
                            "limit": {"type": "number", "default": 20}
                        }
                    }
                ),
                MCPTool(
                    name="get_system_status",
                    description="Get current system health and metrics",
                    input_schema={"type": "object", "properties": {}}
                ),
            ]
        return self.tools_cache
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call an MCP tool with arguments.
        
        Args:
            tool_name: Name of tool to call
            arguments: Tool arguments as dict
            
        Returns:
            Tool execution result
            
        Example:
            result = await client.call_tool("query_rag", {
                "query": "authentication patterns",
                "limit": 5
            })
        """
        await self.connect()
        
        if tool_name == "query_rag":
            return await self._query_rag(arguments)
        elif tool_name == "list_gitea_issues":
            return await self._list_gitea_issues(arguments)
        elif tool_name == "get_system_status":
            return await self._get_system_status(arguments)
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
    
    async def _query_rag(self, args: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute query_rag tool"""
        query = args.get("query", "")
        limit = args.get("limit", 5)
        domain = args.get("domain", "all")
        
        results = await self.rag.query(
            query=query,
            limit=limit,
            domain=domain
        )
        
        return results
    
    async def _list_gitea_issues(self, args: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute list_gitea_issues tool"""
        state = args.get("state", "open")
        limit = args.get("limit", 20)
        
        issues = await self.gitea.list_issues(
            state=state,
            limit=limit
        )
        
        return issues
    
    async def _get_system_status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute get_system_status tool"""
        from core.config import settings
        
        return {
            "database": "Connected" if self.rag else "Disconnected",
            "rag_service": "Ready",
            "gitea_url": settings.gitea_url,
            "tools_available": len(await self.list_tools())
        }
    
    async def get_agent_instructions(self, role: str) -> str:
        """Fetch agent instructions dynamically from MCP server"""
        # Simulate MCP server call
        instructions = {
            "Product Manager": "Define acceptance criteria, manage backlog, and validate roadmap alignment.",
            "QA Engineer": "Write failing tests first, define test strategy, and ensure coverage targets.",
            "Code Reviewer": "Review code changes, enforce standards, and verify tests exist and pass.",
            "Security Analyst": "Scan for vulnerabilities, review sensitive code, and enforce security best practices."
        }
        return instructions.get(role, "Role not found. Please specify a valid role.")


# Singleton instance for agents
_mcp_client = None

def get_mcp_client() -> MCPClient:
    """Get singleton MCP client instance"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
    return _mcp_client
