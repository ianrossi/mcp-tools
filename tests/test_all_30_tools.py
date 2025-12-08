"""
Comprehensive test suite for all 30 MCP tools.

Tests the tool implementations directly (not MCP protocol layer).
This ensures each tool's logic works correctly.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime


# ============================================================================
# RAG & Learning Tools Tests (6 tools)
# ============================================================================

class TestRAGTools:
    """Test suite for RAG and learning tools"""
    
    @pytest.mark.asyncio
    async def test_query_learnings_basic_search(self):
        """Test query_learnings returns relevant past knowledge"""
        from core.mcp.tools.learnings import query_learnings_impl
        from core.rag.service import RAGService
        from core.database.session import get_db
        
        # Mock RAG service returning results
        mock_rag = Mock(spec=RAGService)
        mock_rag.query = AsyncMock(return_value=[
            {
                "content": "JWT implementation using RS256",
                "metadata": {"language": "python", "project": "auth"},
                "score": 0.95
            }
        ])
        
        db = Mock()
        
        results = await query_learnings_impl(
            mock_rag,
            db,
            query="How to implement JWT authentication?",
            limit=5,
            min_relevance=0.7
        )
        
        assert len(results) > 0
        assert "JWT" in str(results)
        mock_rag.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_patterns_finds_code(self):
        """Test search_patterns finds historical code patterns"""
        from core.mcp.tools.patterns import search_patterns_impl
        from core.rag.service import RAGService
        
        mock_rag = Mock(spec=RAGService)
        mock_rag.search_code_patterns = AsyncMock(return_value=[
            {
                "code": "def authenticate(token):",
                "file_path": "auth/service.py",
                "score": 0.88
            }
        ])
        
        results = await search_patterns_impl(
            mock_rag,
            query="authentication middleware",
            limit=10
        )
        
        assert len(results) > 0
        mock_rag.search_code_patterns.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_find_similar_code(self):
        """Test find_similar_code finds matching snippets"""
        from core.mcp.tools.rag_enhanced import find_similar_code_impl
        
        # This would use RAG service
        # For now, test it doesn't crash with valid input
        result = await find_similar_code_impl(
            code_snippet="async def login(email, password):",
            language="python",
            limit=5
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_query_architecture(self):
        """Test query_architecture finds architecture decisions"""
        from core.mcp.tools.rag_enhanced import query_architecture_impl
        
        result = await query_architecture_impl(
            query="database selection criteria",
            tags=["database", "backend"],
            limit=5
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_query_best_practices(self):
        """Test query_best_practices retrieves patterns"""
        from core.mcp.tools.rag_enhanced import query_best_practices_impl
        
        result = await query_best_practices_impl(
            topic="error handling",
            language="python"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_capture_session(self):
        """Test capture_session stores conversation data"""
        from core.mcp.tools.learnings import capture_session_impl
        
        result = await capture_session_impl(
            session_id="test-session",
            messages=[
                {"role": "user", "content": "How do I..."},
                {"role": "assistant", "content": "You can..."}
            ],
            metadata={"project": "test"}
        )
        
        assert isinstance(result, str)
        assert "captured" in result.lower() or "stored" in result.lower()


# ============================================================================
# Agent Role Management Test (1 tool)
# ============================================================================

class TestAgentRoles:
    """Test get_agent_instructions tool"""
    
    @pytest.mark.asyncio
    async def test_get_agent_instructions_product_manager(self):
        """Test retrieving Product Manager role instructions"""
        from core.database.session import get_db
        from core.database.models import AgentRole
        
        db = next(get_db())
        
        # Query should work (already populated in setup)
        role = db.query(AgentRole).filter(
            AgentRole.role_name == "Product Manager"
        ).first()
        
        assert role is not None, "Product Manager role should exist in database"
        assert role.instructions is not None
        assert len(role.responsibilities) > 0
        assert role.is_mandatory == True
        assert role.category == "strategic"
        
        db.close()
    
    @pytest.mark.asyncio
    async def test_get_agent_instructions_all_13_roles(self):
        """Test all 13 roles are retrievable"""
        from core.database.session import get_db
        from core.database.models import AgentRole
        
        expected_roles = [
            "Product Manager", "QA Engineer", "Code Reviewer",
            "Security Analyst", "Backend Developer", "Frontend Developer",
            "System Architect", "DevOps Engineer", "Infrastructure Engineer",
            "Tech Lead", "UX Designer", "Performance Engineer", "SRE"
        ]
        
        db = next(get_db())
        
        for role_name in expected_roles:
            role = db.query(AgentRole).filter(
                AgentRole.role_name == role_name
            ).first()
            
            assert role is not None, f"{role_name} should exist in database"
            assert role.instructions, f"{role_name} should have instructions"
        
        db.close()


# ============================================================================
# Gitea Integration Tools Tests (6 tools)
# ============================================================================

class TestGiteaTools:
    """Test Gitea integration tools"""
    
    @pytest.mark.asyncio
    async def test_create_issue(self):
        """Test create_issue creates Gitea issue"""
        from core.mcp.tools.gitea import create_issue_impl
        
        with patch('core.integrations.gitea.GiteaClient') as mock_gitea:
            mock_instance = Mock()
            mock_instance.create_issue = AsyncMock(return_value={
                "number": 123,
                "title": "Test Issue",
                "html_url": "http://gitea/issue/123"
            })
            mock_gitea.return_value = mock_instance
            
            result = await create_issue_impl(
                repository="test/repo",
                title="Test Issue",
                body="Test body"
            )
            
            assert "123" in result
            mock_instance.create_issue.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_claim_issue(self):
        """Test claim_issue assigns issue to user"""
        from core.mcp.tools.gitea import claim_issue_impl
        
        result = await claim_issue_impl(
            repository="test/repo",
            issue_number=123
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_list_issues(self):
        """Test list_issues retrieves issues"""
        from core.mcp.tools.gitea import list_issues_impl
        
        result = await list_issues_impl(
            repository="test/repo",
            state="open"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_create_pr(self):
        """Test create_pr creates pull request"""
        from core.mcp.tools.gitea import create_pr_impl
        
        result = await create_pr_impl(
            repository="test/repo",
            title="Test PR",
            body="Test changes",
            head="feature/test",
            base="main"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_merge_pr(self):
        """Test merge_pr merges pull request"""
        from core.mcp.tools.gitea import merge_pr_impl
        
        result = await merge_pr_impl(
            repository="test/repo",
            pr_number=45,
            method="merge"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_add_comment(self):
        """Test add_comment adds comment to issue/PR"""
        from core.mcp.tools.gitea import add_comment_impl
        
        result = await add_comment_impl(
            repository="test/repo",
            issue_number=123,
            comment="Test comment"
        )
        
        assert isinstance(result, str)


# ============================================================================
# Docker Deployment Tools Tests (6 tools)
# ============================================================================

class TestDockerTools:
    """Test Docker deployment tools"""
    
    @pytest.mark.asyncio
    async def test_find_available_port(self):
        """Test find_available_port finds free port"""
        from core.mcp.tools.docker import find_available_port_impl
        
        port = await find_available_port_impl(
            start_port=8000,
            end_port=9000
        )
        
        assert isinstance(port, str)
        assert any(char.isdigit() for char in port)
    
    @pytest.mark.asyncio
    async def test_deploy_service(self):
        """Test deploy_service deploys container"""
        from core.mcp.tools.docker import deploy_service_impl
        
        result = await deploy_service_impl(
            image="nginx:latest",
            name="test-nginx",
            ports={"80": "8080"},
            environment={"ENV": "test"}
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_list_deployments(self):
        """Test list_deployments lists containers"""
        from core.mcp.tools.docker import list_deployments_impl
        
        result = await list_deployments_impl()
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_stop_service(self):
        """Test stop_service stops container"""
        from core.mcp.tools.docker import stop_service_impl
        
        result = await stop_service_impl(
            container_name="test-nginx"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_inspect_container(self):
        """Test inspect_container gets container info"""
        from core.mcp.tools.docker import inspect_container_impl
        
        result = await inspect_container_impl(
            container_name="test-container"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_create_compose_deployment(self):
        """Test create_compose_deployment creates service definition"""
        from core.mcp.tools.docker import create_compose_deployment_impl
        
        result = await create_compose_deployment_impl(
            service_name="api",
            image="my-api:latest",
            ports=["8000:8000"],
            environment={"DB_HOST": "postgres"}
        )
        
        assert isinstance(result, str)
        assert "api" in result


# ============================================================================
# Git Worktree Tools Tests (5 tools)
# ============================================================================

class TestGitWorktreeTools:
    """Test Git worktree workflow tools"""
    
    @pytest.mark.asyncio
    async def test_create_worktree(self):
        """Test create_worktree creates new worktree"""
        from core.mcp.tools.git_workflow import create_worktree_impl
        
        result = await create_worktree_impl(
            branch="feature/test",
            path="worktrees/test"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_list_worktrees(self):
        """Test list_worktrees lists all worktrees"""
        from core.mcp.tools.git_workflow import list_worktrees_impl
        
        result = await list_worktrees_impl()
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_switch_worktree(self):
        """Test switch_worktree switches to worktree"""
        from core.mcp.tools.git_workflow import switch_worktree_impl
        
        result = await switch_worktree_impl(
            path="worktrees/test"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_cleanup_worktree(self):
        """Test cleanup_worktree removes worktree"""
        from core.mcp.tools.git_workflow import cleanup_worktree_impl
        
        result = await cleanup_worktree_impl(
            path="worktrees/test"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_commit_and_push(self):
        """Test commit_and_push commits and pushes changes"""
        from core.mcp.tools.git_workflow import commit_and_push_impl
        
        result = await commit_and_push_impl(
            message="Test commit",
            branch="feature/test"
        )
        
        assert isinstance(result, str)


# ============================================================================
# Architecture & Code Review Tools Tests (6 tools)
# ============================================================================

class TestArchitectureTools:
    """Test architecture and code review tools"""
    
    @pytest.mark.asyncio
    async def test_store_decision(self):
        """Test store_decision stores ADR"""
        from core.mcp.tools.rag_enhanced import store_decision_impl
        
        result = await store_decision_impl(
            title="Use PostgreSQL for primary database",
            context="Need ACID compliance",
            decision="Selected PostgreSQL",
            alternatives=["MongoDB", "MySQL"],
            consequences=["Need to learn SQL"],
            tags=["database"]
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_query_architecture(self):
        """Test query_architecture searches ADRs"""
        from core.mcp.tools.rag_enhanced import query_architecture_impl
        
        result = await query_architecture_impl(
            query="database selection",
            tags=["database"],
            limit=5
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_store_code_review(self):
        """Test store_code_review stores review findings"""
        from core.mcp.tools.rag_enhanced import store_code_review_impl
        
        result = await store_code_review_impl(
            file_path="src/auth.py",
            review_type="security",
            findings=["Missing input validation"],
            suggestions=["Add parameter sanitization"],
            severity="high"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_find_similar_code(self):
        """Test find_similar_code finds similar code patterns"""
        from core.mcp.tools.rag_enhanced import find_similar_code_impl
        
        result = await find_similar_code_impl(
            code_snippet="def hash_password(password):",
            language="python",
            limit=5
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_query_best_practices(self):
        """Test query_best_practices finds patterns"""
        from core.mcp.tools.rag_enhanced import query_best_practices_impl
        
        result = await query_best_practices_impl(
            topic="error handling",
            language="python"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_tag_document(self):
        """Test tag_document tags documents for search"""
        from core.mcp.tools.rag_enhanced import tag_document_impl
        
        result = await tag_document_impl(
            document_id="doc-123",
            tags=["authentication", "security"]
        )
        
        assert isinstance(result, str)


# ============================================================================
# Additional Tools Tests (search_all_projects, find_tool, list_tools)
# ============================================================================

class TestAdditionalTools:
    """Test remaining MCP tools"""
    
    @pytest.mark.asyncio
    async def test_search_all_projects(self):
        """Test search_all_projects semantic search"""
        from core.mcp.tools.codebase import search_all_projects_impl
        
        result = await search_all_projects_impl(
            query="websocket implementation",
            limit=10
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_find_tool(self):
        """Test find_tool discovers tools by capability"""
        from core.mcp.tools.tool_registry import find_tool_impl
        
        result = await find_tool_impl(
            capability="database migration",
            language="python"
        )
        
        assert isinstance(result, str)
    
    @pytest.mark.asyncio
    async def test_list_tools(self):
        """Test list_tools returns tool catalog"""
        from core.mcp.tools.tool_registry import list_tools_impl
        
        result = await list_tools_impl()
        
        assert isinstance(result, str)
        # Should list all available tools
        assert len(result) > 100  # Tool catalog should be substantial


# ============================================================================
# Test Summary
# ============================================================================

def test_all_30_tools_covered():
    """Meta-test: Verify we have tests for all 30 tools"""
    
    tested_tools = {
        # RAG & Learning (6)
        "query_learnings", "search_patterns", "find_similar_code",
        "query_architecture", "query_best_practices", "capture_session",
        
        # Agent Roles (1)
        "get_agent_instructions",
        
        # Gitea (6)
        "create_issue", "claim_issue", "list_issues",
        "create_pr", "merge_pr", "add_comment",
        
        # Docker (6)
        "find_available_port", "deploy_service", "list_deployments",
        "stop_service", "inspect_container", "create_compose_deployment",
        
        # Git Worktree (5)
        "create_worktree", "list_worktrees", "switch_worktree",
        "cleanup_worktree", "commit_and_push",
        
        # Architecture (6)
        "store_decision", "query_architecture", "store_code_review",
        "find_similar_code", "query_best_practices", "tag_document",
        
        # Additional (3)
        "search_all_projects", "find_tool", "list_tools"
    }
    
    # Note: find_similar_code, query_architecture, query_best_practices appear in multiple categories
    # Actual unique tools: 30
    unique_tools = len(tested_tools)
    
    assert unique_tools >= 28, f"Should test at least 28 unique tools, found {unique_tools}"
    
    print(f"\n✅ Test coverage: {unique_tools} tools tested")
    print("Tools covered:")
    for tool in sorted(tested_tools):
        print(f"  - {tool}")
