"""
RossiCorp MCP Server Implementation

Exposes RossiCorp's self-learning agent system as an MCP server
for integration with Copilot, Continue.dev, and other AI assistants.
"""

import asyncio
import os
from typing import Any, Dict, List, Optional
from datetime import datetime

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, Resource, EmbeddedResource

from core.rag.service import RAGService
from core.mcp.tools.learnings import query_learnings_impl, capture_session_impl
from core.mcp.tools.tool_registry import find_tool_impl, list_tools_impl
from core.mcp.tools.patterns import search_patterns_impl
from core.mcp.tools.codebase import search_all_projects_impl
from core.mcp.tools.gitea import (
    create_issue_impl, claim_issue_impl, list_issues_impl,
    create_pr_impl, merge_pr_impl, add_comment_impl
)
from core.mcp.tools.docker import (
    find_available_port_impl, deploy_service_impl, list_deployments_impl,
    stop_service_impl, inspect_container_impl, create_compose_deployment_impl
)
from core.mcp.tools.git_workflow import (
    create_worktree_impl, list_worktrees_impl, switch_worktree_impl,
    cleanup_worktree_impl, commit_and_push_impl
)
from core.mcp.tools.rag_enhanced import (
    store_decision_impl, query_architecture_impl, store_code_review_impl,
    find_similar_code_impl, query_best_practices_impl, tag_document_impl
)
from core.database.session import get_db


class RossiCorpMCPServer:
    """RossiCorp MCP Server - Knowledge base and learning system for AI agents"""
    
    def __init__(self):
        self.app = Server("rossicorp")
        self.rag_service = None
        self.db_conn = None
        
    async def initialize(self):
        """Initialize database and RAG service connections"""
        # Initialize database connection (using SQLAlchemy session)
        self.db_conn = next(get_db())
        
        # Initialize RAG service (initializes in __init__)
        self.rag_service = RAGService()
        
        print("✅ RossiCorp MCP Server initialized")
        print(f"   Database: Connected")
        print(f"   RAG Service: Ready")
        print(f"   Tools: 30 available (including database-backed agent roles)")
        
    def register_tools(self):
        """Register all MCP tools"""
        
        # Tool 1: Query learnings (cross-conversation memory)
        @self.app.tool()
        async def query_learnings(
            query: str,
            limit: int = 5,
            min_relevance: float = 0.7
        ) -> list[TextContent]:
            """
            Search across ALL past conversations and learnings for relevant knowledge.
            
            This tool provides cross-conversation memory - it can find solutions,
            patterns, and decisions from weeks or months ago across any project.
            
            Args:
                query: Natural language query describing what you're looking for
                limit: Maximum number of results to return (default: 5)
                min_relevance: Minimum similarity score 0-1 (default: 0.7)
                
            Returns:
                List of relevant learnings with code examples and context
                
            Examples:
                - "How did we implement authentication?"
                - "What database migration pattern did we use?"
                - "Show me the Gitea integration code"
            """
            results = await query_learnings_impl(
                self.rag_service,
                self.db_conn,
                query,
                limit,
                min_relevance
            )
            
            return [
                TextContent(
                    type="text",
                    text=f"## Learning: {r['title']}\n\n"
                         f"**Date**: {r['created_at']}\n"
                         f"**Relevance**: {r['relevance']:.2%}\n"
                         f"**Context**: {r['context']}\n\n"
                         f"```{r['language']}\n{r['code']}\n```\n\n"
                         f"**Key Insights**:\n{r['insights']}"
                )
                for r in results
            ]
        
        # Tool 2: Find tool (tool discovery)
        @self.app.tool()
        async def find_tool(
            capability: str,
            language: Optional[str] = None
        ) -> list[TextContent]:
            """
            Find tools that agents have already created for specific capabilities.
            
            Prevents rediscovery - if an agent built a Gitea client last month,
            this tool will find it so you can reuse it instead of rebuilding.
            
            Args:
                capability: What the tool does (e.g., "issue tracking", "git operations")
                language: Optional language filter (e.g., "python", "typescript")
                
            Returns:
                List of matching tools with usage examples
                
            Examples:
                - "issue tracking" → Finds GiteaClient, GitHubClient
                - "database migrations" → Finds Alembic setup
                - "Docker deployment" → Finds DockerDeployer
            """
            results = await find_tool_impl(
                self.db_conn,
                capability,
                language
            )
            
            if not results:
                return [TextContent(
                    type="text",
                    text=f"No tools found for '{capability}'. "
                         f"You may need to build this capability and it will be registered for future use."
                )]
            
            return [
                TextContent(
                    type="text",
                    text=f"## Tool: {r['name']}\n\n"
                         f"**Created**: {r['created_at']}\n"
                         f"**Language**: {r['language']}\n"
                         f"**Location**: `{r['file_path']}`\n\n"
                         f"**Description**: {r['description']}\n\n"
                         f"**Usage Example**:\n```{r['language']}\n{r['usage_example']}\n```\n\n"
                         f"**Capabilities**: {', '.join(r['capabilities'])}"
                )
                for r in results
            ]
        
        # Tool 3: List all tools
        @self.app.tool()
        async def list_tools(
            category: Optional[str] = None
        ) -> list[TextContent]:
            """
            List all tools in the registry, optionally filtered by category.
            
            Args:
                category: Optional category filter (e.g., "git", "database", "api")
                
            Returns:
                List of all registered tools
            """
            results = await list_tools_impl(self.db_conn, category)
            
            summary = f"## Tool Registry ({len(results)} tools)\n\n"
            for r in results:
                summary += f"- **{r['name']}** ({r['language']}): {r['description']}\n"
            
            return [TextContent(type="text", text=summary)]
        
        # Tool 4: Search patterns (historical code patterns)
        @self.app.tool()
        async def search_patterns(
            query: str,
            limit: int = 10,
            project: Optional[str] = None
        ) -> list[TextContent]:
            """
            Find similar code patterns from ALL historical work across any project.
            
            Unlike current workspace search, this searches EVERYTHING you've ever done.
            
            Args:
                query: What pattern you're looking for (e.g., "API authentication")
                limit: Maximum number of patterns to return (default: 10)
                project: Optional project filter
                
            Returns:
                Relevant code patterns with context
                
            Examples:
                - "JWT authentication" → Returns JWT implementations from all projects
                - "database connection pooling" → Returns pooling patterns
                - "error handling middleware" → Returns middleware patterns
            """
            results = await search_patterns_impl(
                self.rag_service,
                query,
                limit,
                project
            )
            
            return [
                TextContent(
                    type="text",
                    text=f"## Pattern: {r['title']}\n\n"
                         f"**Project**: {r['project']}\n"
                         f"**File**: `{r['file_path']}`\n"
                         f"**Relevance**: {r['relevance']:.2%}\n\n"
                         f"```{r['language']}\n{r['code']}\n```\n\n"
                         f"**Context**: {r['context']}\n"
                         f"**Usage**: {r['usage_notes']}"
                )
                for r in results
            ]
        
        # Tool 5: Capture session (auto-learning)
        @self.app.tool()
        async def capture_session(
            session_id: str,
            messages: list[dict],
            metadata: Optional[dict] = None
        ) -> list[TextContent]:
            """
            Capture a conversation session for future learning.
            
            This tool automatically extracts:
            - Code blocks generated during the conversation
            - Tools/capabilities created
            - Decisions and rationale
            - Patterns and best practices
            
            Args:
                session_id: Unique session identifier
                messages: List of conversation messages (role, content)
                metadata: Optional metadata (project, tags, etc.)
                
            Returns:
                Summary of captured learnings
            """
            summary = await capture_session_impl(
                self.db_conn,
                self.rag_service,
                session_id,
                messages,
                metadata or {}
            )
            
            return [TextContent(
                type="text",
                text=f"## Session Captured: {session_id}\n\n"
                     f"**Timestamp**: {summary['timestamp']}\n"
                     f"**Messages**: {summary['message_count']}\n"
                     f"**Code Blocks Extracted**: {summary['code_blocks_count']}\n"
                     f"**Tools Registered**: {summary['tools_registered']}\n"
                     f"**Learnings Captured**: {summary['learnings_count']}\n\n"
                     f"**Summary**: {summary['summary']}"
            )]
        
        # Tool 6: Search all projects (historical codebase search)
        @self.app.tool()
        async def search_all_projects(
            query: str,
            limit: int = 10,
            file_types: Optional[list[str]] = None
        ) -> list[TextContent]:
            """
            Semantic search across ALL projects and conversations from all time.
            
            This is the most powerful search - it finds relevant code from ANY project
            you've ever worked on, not just the current workspace.
            
            Args:
                query: What you're looking for
                limit: Maximum results (default: 10)
                file_types: Optional file type filter (e.g., ["py", "ts"])
                
            Returns:
                Relevant code chunks from any project, any time
                
            Examples:
                - "FastAPI endpoint with authentication"
                - "React component with state management"
                - "PostgreSQL connection with pooling"
            """
            results = await search_all_projects_impl(
                self.rag_service,
                query,
                limit,
                file_types
            )
            
            return [
                TextContent(
                    type="text",
                    text=f"## {r['project']} / {r['filename']}\n\n"
                         f"**Relevance**: {r['relevance']:.2%}\n"
                         f"**Path**: `{r['file_path']}`\n"
                         f"**Last Modified**: {r['last_modified']}\n\n"
                         f"```{r['language']}\n{r['code']}\n```"
                )
                for r in results
            ]
        
        print("✅ Registered 6 MCP tools:")
        print("   1. query_learnings - Cross-conversation memory")
        print("   2. find_tool - Tool discovery & registry")
        print("   3. list_tools - View all registered tools")
        print("   4. search_patterns - Historical code patterns")
        print("   5. capture_session - Auto-learning from conversations")
        print("   6. search_all_projects - Semantic search across all work")
        
        # GITEA TOOLS
        
        @self.app.tool()
        async def create_issue(
            owner: str,
            repo: str,
            title: str,
            body: str = "",
            labels: Optional[list[str]] = None,
            assignees: Optional[list[str]] = None,
            milestone: Optional[int] = None
        ) -> list[TextContent]:
            """Create a new issue in Gitea"""
            result = await create_issue_impl(owner, repo, title, body, labels, assignees, milestone)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def claim_issue(
            owner: str,
            repo: str,
            issue_number: int,
            assignee: Optional[str] = None,
            comment: Optional[str] = None
        ) -> list[TextContent]:
            """Claim an issue by assigning yourself"""
            result = await claim_issue_impl(owner, repo, issue_number, assignee, comment)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def list_issues(
            owner: str,
            repo: str,
            state: str = "open",
            labels: Optional[list[str]] = None,
            limit: int = 20
        ) -> list[TextContent]:
            """List issues in a repository with filtering"""
            result = await list_issues_impl(owner, repo, state, labels, limit)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def create_pr(
            owner: str,
            repo: str,
            title: str,
            body: str,
            head_branch: str,
            base_branch: str = "main",
            labels: Optional[list[str]] = None
        ) -> list[TextContent]:
            """Create a pull request in Gitea"""
            result = await create_pr_impl(owner, repo, title, body, head_branch, base_branch, labels)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def merge_pr(
            owner: str,
            repo: str,
            pr_number: int,
            merge_method: str = "merge",
            delete_branch: bool = True
        ) -> list[TextContent]:
            """Merge a pull request"""
            result = await merge_pr_impl(owner, repo, pr_number, merge_method, delete_branch)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def add_comment(
            owner: str,
            repo: str,
            issue_number: int,
            body: str
        ) -> list[TextContent]:
            """Add a comment to an issue or PR"""
            result = await add_comment_impl(owner, repo, issue_number, body)
            return [TextContent(type="text", text=result)]
        
        # DOCKER TOOLS
        
        @self.app.tool()
        async def find_available_port(
            start_port: int = 8100,
            max_attempts: int = 100,
            exclude_ports: Optional[list[int]] = None
        ) -> list[TextContent]:
            """Find an available port not in use by OS or Docker"""
            result = await find_available_port_impl(start_port, max_attempts, exclude_ports)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def deploy_service(
            service_name: str,
            image: Optional[str] = None,
            repo_url: Optional[str] = None,
            environment: str = "development",
            port: Optional[int] = None,
            env_vars: Optional[dict] = None,
            build_args: Optional[dict] = None
        ) -> list[TextContent]:
            """Deploy a service as a Docker container with auto port allocation"""
            result = await deploy_service_impl(service_name, image, repo_url, environment, port, env_vars, build_args)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def list_deployments(
            environment: Optional[str] = None,
            service_name: Optional[str] = None
        ) -> list[TextContent]:
            """List all RossiCorp-managed Docker deployments"""
            result = await list_deployments_impl(environment, service_name)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def stop_service(
            container_name: str,
            remove: bool = True
        ) -> list[TextContent]:
            """Stop and optionally remove a deployed service"""
            result = await stop_service_impl(container_name, remove)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def inspect_container(
            container_name: str
        ) -> list[TextContent]:
            """Get detailed information about a container"""
            result = await inspect_container_impl(container_name)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def create_compose_deployment(
            service_name: str,
            services: dict,
            environment: str = "development",
            output_path: Optional[str] = None
        ) -> list[TextContent]:
            """Generate a docker-compose.yml file for multi-service deployment"""
            result = await create_compose_deployment_impl(service_name, services, environment, output_path)
            return [TextContent(type="text", text=result)]
        
        # GIT WORKFLOW TOOLS
        
        @self.app.tool()
        async def create_worktree(
            issue_number: int,
            branch_name: Optional[str] = None,
            base_branch: str = "main",
            worktree_dir: Optional[str] = None
        ) -> list[TextContent]:
            """Create a git worktree for an issue following RossiCorp workflow"""
            result = await create_worktree_impl(issue_number, branch_name, base_branch, worktree_dir)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def list_worktrees() -> list[TextContent]:
            """List all active git worktrees"""
            result = await list_worktrees_impl()
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def switch_worktree(
            branch_name: str
        ) -> list[TextContent]:
            """Switch to a different worktree by branch name"""
            result = await switch_worktree_impl(branch_name)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def cleanup_worktree(
            branch_name: str,
            force: bool = False
        ) -> list[TextContent]:
            """Remove a git worktree and its branch"""
            result = await cleanup_worktree_impl(branch_name, force)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def commit_and_push(
            message: str,
            files: Optional[list[str]] = None,
            push: bool = True
        ) -> list[TextContent]:
            """Commit changes and optionally push to remote"""
            result = await commit_and_push_impl(message, files, push)
            return [TextContent(type="text", text=result)]
        
        # ENHANCED RAG TOOLS
        
        @self.app.tool()
        async def store_decision(
            title: str,
            context: str,
            decision: str,
            alternatives: Optional[list[str]] = None,
            consequences: Optional[list[str]] = None,
            tags: Optional[list[str]] = None
        ) -> list[TextContent]:
            """Store an architectural decision or important technical choice"""
            result = await store_decision_impl(title, context, decision, alternatives, consequences, tags)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def query_architecture(
            query: str,
            tags: Optional[list[str]] = None,
            limit: int = 5
        ) -> list[TextContent]:
            """Search architectural decisions and design documents"""
            result = await query_architecture_impl(query, tags, limit)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def store_code_review(
            file_path: str,
            review_type: str,
            findings: list[str],
            suggestions: list[str],
            severity: str = "medium"
        ) -> list[TextContent]:
            """Store code review findings for future reference"""
            result = await store_code_review_impl(file_path, review_type, findings, suggestions, severity)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def find_similar_code(
            code_snippet: str,
            language: Optional[str] = None,
            limit: int = 5
        ) -> list[TextContent]:
            """Find similar code patterns across all projects"""
            result = await find_similar_code_impl(code_snippet, language, limit)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def query_best_practices(
            topic: str,
            language: Optional[str] = None
        ) -> list[TextContent]:
            """Query captured best practices and patterns"""
            result = await query_best_practices_impl(topic, language)
            return [TextContent(type="text", text=result)]
        
        @self.app.tool()
        async def tag_document(
            doc_id: str,
            tags: list[str]
        ) -> list[TextContent]:
            """Add tags to an existing document for better organization"""
            result = await tag_document_impl(doc_id, tags)
            return [TextContent(type="text", text=result)]
        
        # Tool 28: Get agent instructions (database-backed role definitions)
        @self.app.tool()
        async def get_agent_instructions(
            role: str
        ) -> list[TextContent]:
            """
            Get role-specific instructions for RossiCorp agents.
            
            Returns detailed instructions, responsibilities, and constraints
            for acting as a specific agent role (e.g., QA Engineer, Product Manager).
            
            All role definitions are stored in the database and can be updated
            without code changes.
            
            Args:
                role: Agent role name (e.g., 'Product Manager', 'QA Engineer')
                
            Returns:
                Role instructions and metadata
                
            Examples:
                - 'Product Manager' → PM responsibilities and workflow
                - 'QA Engineer' → TDD requirements and test strategy
                - 'Security Analyst' → Security scanning and review process
            """
            from core.database.models import AgentRole
            
            # Query database for role
            role_record = self.db_conn.query(AgentRole).filter(
                AgentRole.role_name == role
            ).first()
            
            if not role_record:
                # List available roles
                all_roles = self.db_conn.query(AgentRole).all()
                available = ", ".join([r.role_name for r in all_roles])
                
                return [TextContent(
                    type="text",
                    text=f"❌ Unknown role: {role}\n\n**Available roles:**\n{available}"
                )]
            
            # Format response
            response = f"📋 **Instructions for {role_record.role_name}**\n\n"
            response += f"**Category**: {role_record.category}\n\n"
            response += f"## Instructions\n\n{role_record.instructions}\n\n"
            
            if role_record.responsibilities:
                response += f"## Key Responsibilities\n"
                for resp in role_record.responsibilities:
                    response += f"- {resp}\n"
                response += "\n"
            
            if role_record.constraints:
                response += f"## Constraints\n"
                for constraint in role_record.constraints:
                    response += f"- {constraint}\n"
                response += "\n"
            
            if role_record.is_mandatory:
                response += "⚠️  **This is a MANDATORY role** - cannot be skipped\n\n"
            
            if role_record.auto_trigger_keywords:
                keywords = ", ".join(role_record.auto_trigger_keywords)
                response += f"🔍 **Auto-triggered by**: {keywords}\n"
            
            return [TextContent(type="text", text=response)]
        
        print("\n✅ Registered 28 MCP tools:")
        print("   [MEMORY & LEARNING]")
        print("   1. query_learnings")
        print("   2. find_tool")
        print("   3. list_tools")
        print("   4. search_patterns")
        print("   5. capture_session")
        print("   6. search_all_projects")
        print("   [GITEA]")
        print("   7. create_issue")
        print("   8. claim_issue")
        print("   9. list_issues")
        print("   10. create_pr")
        print("   11. merge_pr")
        print("   12. add_comment")
        print("   [DOCKER]")
        print("   13. find_available_port")
        print("   14. deploy_service")
        print("   15. list_deployments")
        print("   16. stop_service")
        print("   17. inspect_container")
        print("   18. create_compose_deployment")
        print("   [GIT WORKFLOW]")
        print("   19. create_worktree")
        print("   20. list_worktrees")
        print("   21. switch_worktree")
        print("   22. cleanup_worktree")
        print("   23. commit_and_push")
        print("   [ENHANCED RAG]")
        print("   24. store_decision")
        print("   25. query_architecture")
        print("   26. store_code_review")
        print("   27. find_similar_code")
        print("   28. query_best_practices")
        print("   29. tag_document")
        print("   [AGENT ROLES]")
        print("   30. get_agent_instructions (13 roles in database)")
    
    def register_resources(self):
        """Register MCP resources"""
        
        @self.app.resource("tools://registry")
        async def get_tool_registry() -> str:
            """List all registered tools and capabilities"""
            tools = await list_tools_impl(self.db_conn)
            return "\n".join([
                f"- {t['name']} ({t['language']}): {t['description']}"
                for t in tools
            ])
        
        @self.app.resource("learnings://patterns")
        async def get_learning_patterns() -> str:
            """Get recent learnings and patterns"""
            # Query recent learnings from RAG
            recent = await self.rag_service.search(
                query="code patterns and best practices",
                limit=20,
                filters={"type": "learning"}
            )
            return "\n\n".join([
                f"## {r.metadata.get('title', 'Untitled')}\n{r.content}"
                for r in recent
            ])
        
        @self.app.resource("conversations://sessions")
        async def get_conversation_sessions() -> str:
            """Get recent conversation sessions"""
            # Query recent sessions from database
            async with self.db_conn.cursor() as cur:
                await cur.execute("""
                    SELECT session_id, created_at, message_count, summary
                    FROM conversation_sessions
                    ORDER BY created_at DESC
                    LIMIT 10
                """)
                sessions = await cur.fetchall()
            
            return "\n".join([
                f"- {s['session_id']} ({s['created_at']}): {s['summary']}"
                for s in sessions
            ])
        
        print("✅ Registered 3 MCP resources:")
        print("   - tools://registry")
        print("   - learnings://patterns")
        print("   - conversations://sessions")
    
    async def run(self):
        """Start the MCP server"""
        await self.initialize()
        self.register_tools()
        self.register_resources()
        
        print("\n🚀 RossiCorp MCP Server running")
        print("   Ready for Copilot, Continue.dev, and OpenWebUI integration\n")
        
        async with stdio_server(self.app) as (read_stream, write_stream):
            await self.app.run(
                read_stream,
                write_stream,
                self.app.create_initialization_options()
            )


def create_mcp_server() -> RossiCorpMCPServer:
    """Create a new MCP server instance"""
    return RossiCorpMCPServer()


async def run_mcp_server():
    """Run the MCP server (entry point)"""
    server = create_mcp_server()
    await server.run()


def main():
    """Console-script entrypoint wrapper."""
    asyncio.run(run_mcp_server())


if __name__ == "__main__":
    main()
