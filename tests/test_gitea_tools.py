"""Tests for Gitea MCP tools (16 tools)."""

import pytest
from unittest.mock import patch, MagicMock
from core.mcp.tools.gitea import (
    create_issue_impl,
    list_issues_impl,
    get_issue_impl,
    update_issue_impl,
    close_issue_impl,
    create_pull_request_impl,
    list_pull_requests_impl,
    merge_pull_request_impl,
    create_milestone_impl,
    list_milestones_impl,
    update_milestone_impl,
    close_milestone_impl,
    create_label_impl,
    list_labels_impl,
    add_comment_impl,
    search_issues_impl,
)


class TestIssueOperations:
    """Test issue creation, retrieval, and management."""
    
    def test_create_issue_success(self, mock_gitea_api):
        """Test creating an issue successfully."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = create_issue_impl(
                title="Test Issue",
                body="Test description",
                labels=["bug"],
                assignee="ianrossi"
            )
            
            assert result["status"] == "success"
            assert result["issue_number"] == 42
            assert "url" in result
            
            mock_gitea_api.create_issue.assert_called_once()
    
    def test_create_issue_missing_title(self):
        """Test creating issue without title fails."""
        with pytest.raises(ValueError, match="title is required"):
            create_issue_impl(title="", body="Test")
    
    def test_list_issues_with_filters(self, mock_gitea_api):
        """Test listing issues with state and label filters."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = list_issues_impl(state="open", labels=["bug"])
            
            assert result["status"] == "success"
            assert len(result["issues"]) > 0
            assert result["issues"][0]["number"] == 42
    
    def test_get_issue_by_number(self, mock_gitea_api):
        """Test retrieving specific issue by number."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = get_issue_impl(issue_number=42)
            
            assert result["status"] == "success"
            assert result["issue"]["number"] == 42
            assert result["issue"]["title"] == "Test Issue"
    
    def test_update_issue_title_and_labels(self, mock_gitea_api):
        """Test updating issue title and labels."""
        mock_gitea_api.update_issue.return_value = {
            "number": 42,
            "title": "Updated Title",
            "labels": [{"name": "enhancement"}]
        }
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = update_issue_impl(
                issue_number=42,
                title="Updated Title",
                labels=["enhancement"]
            )
            
            assert result["status"] == "success"
            assert result["issue"]["title"] == "Updated Title"
    
    def test_close_issue(self, mock_gitea_api):
        """Test closing an issue."""
        mock_gitea_api.close_issue.return_value = {"number": 42, "state": "closed"}
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = close_issue_impl(issue_number=42)
            
            assert result["status"] == "success"
            assert result["issue"]["state"] == "closed"
    
    def test_search_issues_by_query(self, mock_gitea_api):
        """Test searching issues with text query."""
        mock_gitea_api.search_issues.return_value = [
            {"number": 42, "title": "Authentication bug"}
        ]
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = search_issues_impl(query="authentication")
            
            assert result["status"] == "success"
            assert len(result["issues"]) == 1
            assert "authentication" in result["issues"][0]["title"].lower()


class TestPullRequestOperations:
    """Test pull request creation and management."""
    
    def test_create_pull_request(self, mock_gitea_api):
        """Test creating a pull request."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = create_pull_request_impl(
                title="Add authentication feature",
                head="feature/auth",
                base="main",
                body="Implements OAuth2 authentication"
            )
            
            assert result["status"] == "success"
            assert result["pr_number"] == 10
            mock_gitea_api.create_pull_request.assert_called_once()
    
    def test_list_pull_requests(self, mock_gitea_api):
        """Test listing pull requests."""
        mock_gitea_api.list_pull_requests.return_value = [
            {"number": 10, "title": "Test PR", "state": "open"}
        ]
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = list_pull_requests_impl(state="open")
            
            assert result["status"] == "success"
            assert len(result["pull_requests"]) == 1
    
    def test_merge_pull_request(self, mock_gitea_api):
        """Test merging a pull request."""
        mock_gitea_api.merge_pull_request.return_value = {
            "number": 10,
            "merged": True
        }
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = merge_pull_request_impl(pr_number=10, merge_method="squash")
            
            assert result["status"] == "success"
            assert result["merged"] == True


class TestMilestoneOperations:
    """Test milestone creation and management."""
    
    def test_create_milestone(self, mock_gitea_api):
        """Test creating a milestone."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = create_milestone_impl(
                title="v1.0",
                description="First release",
                due_date="2024-12-31"
            )
            
            assert result["status"] == "success"
            assert result["milestone"]["title"] == "v1.0"
    
    def test_list_milestones(self, mock_gitea_api):
        """Test listing milestones."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = list_milestones_impl(state="open")
            
            assert result["status"] == "success"
            assert len(result["milestones"]) > 0
    
    def test_update_milestone(self, mock_gitea_api):
        """Test updating milestone properties."""
        mock_gitea_api.update_milestone.return_value = {
            "id": 1,
            "title": "v1.1",
            "state": "open"
        }
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = update_milestone_impl(milestone_id=1, title="v1.1")
            
            assert result["status"] == "success"
            assert result["milestone"]["title"] == "v1.1"
    
    def test_close_milestone(self, mock_gitea_api):
        """Test closing a milestone."""
        mock_gitea_api.close_milestone.return_value = {"id": 1, "state": "closed"}
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = close_milestone_impl(milestone_id=1)
            
            assert result["status"] == "success"
            assert result["milestone"]["state"] == "closed"


class TestLabelOperations:
    """Test label creation and management."""
    
    def test_create_label(self, mock_gitea_api):
        """Test creating a label."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = create_label_impl(
                name="bug",
                color="#ff0000",
                description="Something isn't working"
            )
            
            assert result["status"] == "success"
            assert result["label"]["name"] == "bug"
    
    def test_list_labels(self, mock_gitea_api):
        """Test listing all labels."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = list_labels_impl()
            
            assert result["status"] == "success"
            assert len(result["labels"]) > 0


class TestCommentOperations:
    """Test issue/PR comment management."""
    
    def test_add_comment_to_issue(self, mock_gitea_api):
        """Test adding a comment to an issue."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = add_comment_impl(
                issue_number=42,
                body="This is a test comment"
            )
            
            assert result["status"] == "success"
            assert result["comment"]["body"] == "Test comment"
    
    def test_add_comment_with_mention(self, mock_gitea_api):
        """Test adding a comment with user mention."""
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = add_comment_impl(
                issue_number=42,
                body="@ianrossi please review this"
            )
            
            assert result["status"] == "success"
            mock_gitea_api.add_comment.assert_called_once()


class TestErrorHandling:
    """Test error scenarios and edge cases."""
    
    def test_create_issue_with_api_error(self, mock_gitea_api):
        """Test handling API errors gracefully."""
        mock_gitea_api.create_issue.side_effect = Exception("API Error")
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = create_issue_impl(title="Test", body="Test")
            
            assert result["status"] == "error"
            assert "API Error" in result["message"]
    
    def test_get_nonexistent_issue(self, mock_gitea_api):
        """Test retrieving issue that doesn't exist."""
        mock_gitea_api.get_issue.side_effect = Exception("Issue not found")
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = get_issue_impl(issue_number=999)
            
            assert result["status"] == "error"
    
    def test_merge_already_merged_pr(self, mock_gitea_api):
        """Test merging already-merged PR."""
        mock_gitea_api.merge_pull_request.side_effect = Exception("Already merged")
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            result = merge_pull_request_impl(pr_number=10)
            
            assert result["status"] == "error"


class TestIntegration:
    """Integration tests for common workflows."""
    
    def test_create_issue_with_milestone_and_labels(self, mock_gitea_api):
        """Test creating issue with milestone and labels in one call."""
        mock_gitea_api.create_milestone.return_value = {"id": 1, "title": "v1.0"}
        mock_gitea_api.create_label.return_value = {"id": 1, "name": "bug"}
        mock_gitea_api.create_issue.return_value = {
            "number": 42,
            "title": "Test",
            "milestone": {"id": 1},
            "labels": [{"name": "bug"}]
        }
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            # Create milestone
            milestone = create_milestone_impl(title="v1.0")
            
            # Create label
            label = create_label_impl(name="bug", color="#ff0000")
            
            # Create issue with both
            result = create_issue_impl(
                title="Test Issue",
                body="Test",
                milestone_id=1,
                labels=["bug"]
            )
            
            assert result["status"] == "success"
            assert result["issue"]["milestone"]["id"] == 1
    
    def test_full_pr_workflow(self, mock_gitea_api):
        """Test complete PR workflow: create → review → merge."""
        mock_gitea_api.create_pull_request.return_value = {
            "number": 10,
            "state": "open"
        }
        mock_gitea_api.add_comment.return_value = {"id": 1}
        mock_gitea_api.merge_pull_request.return_value = {"merged": True}
        
        with patch('core.mcp.tools.gitea.get_gitea_client', return_value=mock_gitea_api):
            # Create PR
            pr = create_pull_request_impl(
                title="Feature",
                head="feature/test",
                base="main"
            )
            assert pr["status"] == "success"
            
            # Add review comment
            comment = add_comment_impl(
                issue_number=10,
                body="Looks good!"
            )
            assert comment["status"] == "success"
            
            # Merge PR
            merge = merge_pull_request_impl(pr_number=10)
            assert merge["status"] == "success"
