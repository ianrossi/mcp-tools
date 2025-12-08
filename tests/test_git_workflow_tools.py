"""Tests for Git Workflow MCP tools (10 tools)."""

import pytest
import os
from unittest.mock import patch, MagicMock
from core.mcp.tools.git_workflow import (
    create_worktree_impl,
    list_worktrees_impl,
    remove_worktree_impl,
    switch_branch_impl,
    create_branch_impl,
    commit_changes_impl,
    push_changes_impl,
    pull_changes_impl,
    git_status_impl,
    cleanup_merged_branches_impl,
)


class TestWorktreeManagement:
    """Test git worktree operations."""
    
    def test_create_worktree_new_branch(self, mock_git_repo, temp_workspace):
        """Test creating worktree with new branch."""
        with patch('git.Repo', return_value=mock_git_repo):
            result = create_worktree_impl(
                branch="feature/new-feature",
                path=os.path.join(temp_workspace, "worktrees/feature-new-feature")
            )
            
            assert result["status"] == "success"
            assert "feature/new-feature" in result["branch"]
            mock_git_repo.git.worktree.assert_called_once()
    
    def test_create_worktree_existing_branch(self, mock_git_repo, temp_workspace):
        """Test creating worktree from existing branch."""
        mock_git_repo.heads = [MagicMock(name="feature/existing")]
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = create_worktree_impl(
                branch="feature/existing",
                path=os.path.join(temp_workspace, "worktrees/feature-existing"),
                create_new=False
            )
            
            assert result["status"] == "success"
    
    def test_list_worktrees(self, mock_git_repo):
        """Test listing all worktrees."""
        mock_git_repo.git.worktree.return_value = (
            "/Users/ianrossi/rossicorp [main]\n"
            "/Users/ianrossi/rossicorp/worktrees/feature-auth [feature/auth]"
        )
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = list_worktrees_impl()
            
            assert result["status"] == "success"
            assert len(result["worktrees"]) >= 1
    
    def test_remove_worktree(self, mock_git_repo, temp_workspace):
        """Test removing a worktree."""
        worktree_path = os.path.join(temp_workspace, "worktrees/feature-test")
        os.makedirs(worktree_path, exist_ok=True)
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = remove_worktree_impl(path=worktree_path)
            
            assert result["status"] == "success"
            mock_git_repo.git.worktree.assert_called_with("remove", worktree_path)


class TestBranchOperations:
    """Test branch creation and switching."""
    
    def test_create_branch_from_main(self, mock_git_repo):
        """Test creating new branch from main."""
        with patch('git.Repo', return_value=mock_git_repo):
            result = create_branch_impl(
                branch_name="feature/test",
                from_branch="main"
            )
            
            assert result["status"] == "success"
            assert result["branch"] == "feature/test"
    
    def test_switch_to_existing_branch(self, mock_git_repo):
        """Test switching to existing branch."""
        mock_git_repo.heads = [MagicMock(name="feature/test")]
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = switch_branch_impl(branch_name="feature/test")
            
            assert result["status"] == "success"
            mock_git_repo.git.checkout.assert_called_once_with("feature/test")
    
    def test_switch_to_nonexistent_branch_fails(self, mock_git_repo):
        """Test switching to branch that doesn't exist."""
        mock_git_repo.git.checkout.side_effect = Exception("Branch not found")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = switch_branch_impl(branch_name="nonexistent")
            
            assert result["status"] == "error"


class TestCommitOperations:
    """Test committing and pushing changes."""
    
    def test_git_status_with_changes(self, mock_git_repo):
        """Test getting git status with uncommitted changes."""
        mock_git_repo.git.status.return_value = (
            "On branch main\n"
            "Changes not staged for commit:\n"
            "  modified:   src/main.py\n"
            "Untracked files:\n"
            "  src/new.py"
        )
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = git_status_impl()
            
            assert result["status"] == "success"
            assert "main" in result["branch"]
            assert len(result["changes"]) > 0
    
    def test_git_status_clean_working_tree(self, mock_git_repo):
        """Test git status with no changes."""
        mock_git_repo.git.status.return_value = "On branch main\nnothing to commit"
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = git_status_impl()
            
            assert result["status"] == "success"
            assert result["clean"] == True
    
    def test_commit_changes_with_message(self, mock_git_repo):
        """Test committing changes with message."""
        mock_git_repo.index.add = MagicMock()
        mock_git_repo.index.commit = MagicMock(return_value="abc123")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = commit_changes_impl(
                message="feat: Add authentication",
                files=["src/auth.py"]
            )
            
            assert result["status"] == "success"
            assert "abc123" in result["commit_hash"]
    
    def test_commit_all_changes(self, mock_git_repo):
        """Test committing all changes (no specific files)."""
        mock_git_repo.git.add = MagicMock()
        mock_git_repo.index.commit = MagicMock(return_value="def456")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = commit_changes_impl(
                message="fix: Bug fixes",
                add_all=True
            )
            
            assert result["status"] == "success"
            mock_git_repo.git.add.assert_called_with(A=True)
    
    def test_push_changes_to_remote(self, mock_git_repo):
        """Test pushing changes to remote."""
        mock_remote = MagicMock()
        mock_git_repo.remote.return_value = mock_remote
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = push_changes_impl(
                remote="origin",
                branch="feature/test"
            )
            
            assert result["status"] == "success"
            mock_remote.push.assert_called_once()
    
    def test_push_with_force(self, mock_git_repo):
        """Test force pushing changes."""
        mock_remote = MagicMock()
        mock_git_repo.remote.return_value = mock_remote
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = push_changes_impl(
                remote="origin",
                branch="feature/test",
                force=True
            )
            
            assert result["status"] == "success"
    
    def test_pull_changes_from_remote(self, mock_git_repo):
        """Test pulling changes from remote."""
        mock_remote = MagicMock()
        mock_git_repo.remote.return_value = mock_remote
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = pull_changes_impl(
                remote="origin",
                branch="main"
            )
            
            assert result["status"] == "success"
            mock_remote.pull.assert_called_once()


class TestCleanupOperations:
    """Test branch cleanup and maintenance."""
    
    def test_cleanup_merged_branches(self, mock_git_repo):
        """Test cleaning up merged branches."""
        # Mock merged branches
        mock_git_repo.git.branch.return_value = (
            "  feature/merged-1\n"
            "  feature/merged-2\n"
            "* main"
        )
        mock_git_repo.git.branch = MagicMock()
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = cleanup_merged_branches_impl(base_branch="main")
            
            assert result["status"] == "success"
            assert "cleaned_branches" in result
    
    def test_cleanup_preserves_unmerged_branches(self, mock_git_repo):
        """Test that cleanup doesn't delete unmerged branches."""
        mock_git_repo.git.branch.side_effect = [
            "  feature/unmerged\n* main",  # List branches
            "",  # Merged branches (empty)
        ]
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = cleanup_merged_branches_impl(base_branch="main")
            
            assert result["status"] == "success"
            assert len(result.get("cleaned_branches", [])) == 0


class TestErrorHandling:
    """Test error scenarios."""
    
    def test_create_worktree_invalid_path(self, mock_git_repo):
        """Test creating worktree with invalid path."""
        mock_git_repo.git.worktree.side_effect = Exception("Invalid path")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = create_worktree_impl(
                branch="feature/test",
                path="/invalid/path"
            )
            
            assert result["status"] == "error"
    
    def test_commit_with_no_changes(self, mock_git_repo):
        """Test committing when there are no changes."""
        mock_git_repo.index.commit.side_effect = Exception("nothing to commit")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = commit_changes_impl(message="Empty commit")
            
            assert result["status"] == "error"
    
    def test_push_to_nonexistent_remote(self, mock_git_repo):
        """Test pushing to remote that doesn't exist."""
        mock_git_repo.remote.side_effect = Exception("Remote not found")
        
        with patch('git.Repo', return_value=mock_git_repo):
            result = push_changes_impl(remote="nonexistent", branch="main")
            
            assert result["status"] == "error"


class TestIntegration:
    """Integration tests for git workflows."""
    
    def test_feature_branch_workflow(self, mock_git_repo, temp_workspace):
        """Test complete feature branch workflow."""
        mock_git_repo.index.commit = MagicMock(return_value="abc123")
        mock_remote = MagicMock()
        mock_git_repo.remote.return_value = mock_remote
        
        with patch('git.Repo', return_value=mock_git_repo):
            # Create feature branch
            branch_result = create_branch_impl(
                branch_name="feature/test",
                from_branch="main"
            )
            assert branch_result["status"] == "success"
            
            # Make changes and commit
            commit_result = commit_changes_impl(
                message="feat: Add feature",
                add_all=True
            )
            assert commit_result["status"] == "success"
            
            # Push to remote
            push_result = push_changes_impl(
                remote="origin",
                branch="feature/test"
            )
            assert push_result["status"] == "success"
    
    def test_worktree_workflow(self, mock_git_repo, temp_workspace):
        """Test worktree-based development workflow."""
        worktree_path = os.path.join(temp_workspace, "worktrees/feature-test")
        
        with patch('git.Repo', return_value=mock_git_repo):
            # Create worktree
            create_result = create_worktree_impl(
                branch="feature/test",
                path=worktree_path
            )
            assert create_result["status"] == "success"
            
            # List worktrees
            list_result = list_worktrees_impl()
            assert list_result["status"] == "success"
            
            # Remove worktree (cleanup)
            os.makedirs(worktree_path, exist_ok=True)
            remove_result = remove_worktree_impl(path=worktree_path)
            assert remove_result["status"] == "success"
