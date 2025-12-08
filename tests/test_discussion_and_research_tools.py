"""Tests for Discussion and Research Practice MCP tools (8 tools)."""

import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock
from core.mcp.tools.discussion import (
    create_discussion_impl,
    check_discussion_updates_impl,
    respond_to_discussion_impl,
    close_discussion_impl,
)
from core.mcp.tools.research_practices import (
    research_best_practice_impl,
    store_validated_practice_impl,
    update_practice_status_impl,
    compare_practices_impl,
)


class TestDiscussionWorkflow:
    """Test Gitea discussion management."""
    
    def test_create_discussion_issue(self, mock_gitea_api, db_session):
        """Test creating a discussion issue."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            with patch('core.mcp.tools.discussion.get_db', return_value=db_session):
                result = create_discussion_impl(
                    title="Discussion: Authentication Strategy",
                    initial_context="Should we use OAuth2 or JWT?"
                )
                
                assert result["status"] == "success"
                assert result["discussion_id"] == 42
                assert "url" in result
    
    def test_create_discussion_auto_labels(self, mock_gitea_api):
        """Test that discussions get auto-labeled."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            result = create_discussion_impl(
                title="Discussion: Performance",
                initial_context="How to optimize queries?"
            )
            
            assert result["status"] == "success"
            # Verify "discussion" label was requested
            mock_gitea_api.create_issue.assert_called_once()
            call_args = mock_gitea_api.create_issue.call_args
            assert "discussion" in call_args[1].get("labels", [])
    
    def test_check_discussion_updates_new_comments(self, mock_gitea_api, db_session):
        """Test detecting new user comments."""
        # Seed database with pending update
        db_session.execute(
            "INSERT INTO discussion_updates (discussion_id, user_comment_count, notification_sent) "
            "VALUES (42, 1, FALSE)"
        )
        db_session.commit()
        
        mock_gitea_api.list_comments.return_value = [
            {
                "id": 1,
                "body": "What about OAuth2?",
                "user": {"login": "ianrossi"},
                "created_at": "2024-12-02T10:00:00Z"
            }
        ]
        
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            with patch('core.mcp.tools.discussion.get_db', return_value=db_session):
                result = check_discussion_updates_impl(discussion_id=42)
                
                assert result["status"] == "updates_found"
                assert len(result["discussions"]) == 1
                assert result["discussions"][0]["new_comment_count"] == 1
    
    def test_check_discussion_updates_no_updates(self, db_session):
        """Test checking when there are no new comments."""
        with patch('core.mcp.tools.discussion.get_db', return_value=db_session):
            result = check_discussion_updates_impl(discussion_id=999)
            
            assert result["status"] == "no_updates"
    
    def test_respond_to_discussion(self, mock_gitea_api):
        """Test posting agent response to discussion."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            result = respond_to_discussion_impl(
                discussion_id=42,
                response="Here's my analysis of OAuth2 vs JWT..."
            )
            
            assert result["status"] == "posted"
            assert "reminder" in result
            mock_gitea_api.add_comment.assert_called_once()
    
    def test_respond_with_agent_marker(self, mock_gitea_api):
        """Test that agent responses are marked with 🤖."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            result = respond_to_discussion_impl(
                discussion_id=42,
                response="My response"
            )
            
            # Verify 🤖 marker was added
            call_args = mock_gitea_api.add_comment.call_args
            assert "🤖" in call_args[1]["body"]
    
    def test_close_discussion_with_summary(self, mock_gitea_api):
        """Test closing discussion with summary."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            result = close_discussion_impl(
                discussion_id=42,
                summary="Decided to use OAuth2 for better security"
            )
            
            assert result["status"] == "closed"
            mock_gitea_api.close_issue.assert_called_once_with(42)


class TestResearchPractices:
    """Test research-driven best practices workflow."""
    
    def test_research_best_practice_internet_sources(self, mock_rag_service):
        """Test researching best practice from Internet."""
        with patch('core.mcp.tools.research_practices.fetch_web_sources') as mock_fetch:
            mock_fetch.return_value = [
                {
                    "url": "https://auth0.com/docs/oauth2",
                    "title": "OAuth2 Best Practices",
                    "content": "Use PKCE for public clients..."
                }
            ]
            
            result = research_best_practice_impl(
                topic="authentication",
                query="OAuth2 best practices"
            )
            
            assert result["status"] == "success"
            assert len(result["sources"]) > 0
            assert "url" in result["sources"][0]
    
    def test_store_validated_practice_with_sources(self, db_session, mock_rag_service):
        """Test storing practice after validation (research + testing)."""
        with patch('core.mcp.tools.research_practices.get_db', return_value=db_session):
            with patch('core.mcp.tools.research_practices.get_rag_service', return_value=mock_rag_service):
                result = store_validated_practice_impl(
                    topic="authentication",
                    practice="Use OAuth2 with PKCE for mobile apps",
                    research_sources=[
                        {"url": "https://auth0.com/docs", "title": "Auth0 Docs"}
                    ],
                    test_results={
                        "test_file": "tests/test_oauth.py",
                        "passed": 15,
                        "failed": 0,
                        "coverage": 92
                    },
                    alternatives_considered=[
                        "JWT tokens (rejected: no refresh mechanism)"
                    ]
                )
                
                assert result["status"] == "success"
                assert result["practice"]["status"] == "experimental"
    
    def test_store_practice_without_testing_fails(self):
        """Test that storing practice without test results fails."""
        with pytest.raises(ValueError, match="test_results required"):
            store_validated_practice_impl(
                topic="authentication",
                practice="Use OAuth2",
                research_sources=[{"url": "test.com"}],
                test_results=None  # Missing!
            )
    
    def test_update_practice_status_to_proven(self, db_session):
        """Test updating practice status from experimental to proven."""
        # Seed database with experimental practice
        db_session.execute("""
            INSERT INTO best_practices (topic, practice, status, metadata)
            VALUES ('auth', 'OAuth2', 'experimental', '{}')
        """)
        db_session.commit()
        
        with patch('core.mcp.tools.research_practices.get_db', return_value=db_session):
            result = update_practice_status_impl(
                practice_id=1,
                new_status="proven",
                notes="Validated in production for 6 months, no issues"
            )
            
            assert result["status"] == "success"
            assert result["practice"]["status"] == "proven"
    
    def test_update_practice_status_to_deprecated(self, db_session):
        """Test deprecating a practice when better alternative found."""
        with patch('core.mcp.tools.research_practices.get_db', return_value=db_session):
            result = update_practice_status_impl(
                practice_id=1,
                new_status="deprecated",
                notes="Superseded by OAuth2.1 with better security"
            )
            
            assert result["status"] == "success"
            assert result["practice"]["status"] == "deprecated"
    
    def test_compare_practices_multiple_alternatives(self, mock_rag_service):
        """Test comparing multiple practice alternatives."""
        with patch('core.mcp.tools.research_practices.get_rag_service', return_value=mock_rag_service):
            result = compare_practices_impl(
                topic="authentication",
                practices=[
                    {"name": "OAuth2", "pros": ["Standard", "Secure"], "cons": ["Complex"]},
                    {"name": "JWT", "pros": ["Simple"], "cons": ["No revocation"]},
                    {"name": "Session", "pros": ["Familiar"], "cons": ["Not stateless"]}
                ]
            )
            
            assert result["status"] == "success"
            assert "comparison" in result
            assert len(result["practices"]) == 3


class TestIntegration:
    """Integration tests for discussion + research workflows."""
    
    def test_full_discussion_workflow(self, mock_gitea_api, db_session):
        """Test complete discussion lifecycle."""
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            with patch('core.mcp.tools.discussion.get_db', return_value=db_session):
                # Create discussion
                create_result = create_discussion_impl(
                    title="Discussion: Best Auth Strategy",
                    initial_context="Evaluating options"
                )
                assert create_result["status"] == "success"
                discussion_id = create_result["discussion_id"]
                
                # User comments (simulated via webhook)
                db_session.execute("""
                    INSERT INTO discussion_updates 
                    (discussion_id, user_comment_count, notification_sent)
                    VALUES (%s, 1, FALSE)
                """, (discussion_id,))
                db_session.commit()
                
                # Agent checks for updates
                check_result = check_discussion_updates_impl(discussion_id=discussion_id)
                assert check_result["status"] == "updates_found"
                
                # Agent responds
                respond_result = respond_to_discussion_impl(
                    discussion_id=discussion_id,
                    response="Based on research, OAuth2 is best"
                )
                assert respond_result["status"] == "posted"
                
                # Close discussion
                close_result = close_discussion_impl(
                    discussion_id=discussion_id,
                    summary="Decided on OAuth2"
                )
                assert close_result["status"] == "closed"
    
    def test_research_then_store_workflow(self, db_session, mock_rag_service):
        """Test research → test → store validated practice workflow."""
        # Step 1: Research
        with patch('core.mcp.tools.research_practices.fetch_web_sources') as mock_fetch:
            mock_fetch.return_value = [{"url": "test.com", "content": "Best practice"}]
            
            research_result = research_best_practice_impl(
                topic="caching",
                query="Redis caching patterns"
            )
            assert research_result["status"] == "success"
        
        # Step 2: Manual testing (not shown, happens outside tool)
        
        # Step 3: Store validated practice
        with patch('core.mcp.tools.research_practices.get_db', return_value=db_session):
            with patch('core.mcp.tools.research_practices.get_rag_service', return_value=mock_rag_service):
                store_result = store_validated_practice_impl(
                    topic="caching",
                    practice="Use Redis with TTL for session caching",
                    research_sources=research_result["sources"],
                    test_results={"passed": 10, "coverage": 85},
                    alternatives_considered=["Memcached (rejected: no persistence)"]
                )
                assert store_result["status"] == "success"
                assert store_result["practice"]["status"] == "experimental"


class TestErrorHandling:
    """Test error scenarios."""
    
    def test_create_discussion_with_api_error(self, mock_gitea_api):
        """Test handling Gitea API errors."""
        mock_gitea_api.create_issue.side_effect = Exception("API error")
        
        with patch('core.mcp.tools.discussion.get_gitea_client', return_value=mock_gitea_api):
            result = create_discussion_impl(
                title="Test",
                initial_context="Test"
            )
            
            assert result["status"] == "error"
    
    def test_research_with_network_error(self):
        """Test handling network errors during research."""
        with patch('core.mcp.tools.research_practices.fetch_web_sources') as mock_fetch:
            mock_fetch.side_effect = Exception("Network timeout")
            
            result = research_best_practice_impl(
                topic="test",
                query="test"
            )
            
            assert result["status"] == "error"
