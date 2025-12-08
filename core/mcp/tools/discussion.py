"""
Gitea Discussion Manager
Enables agent-human conversations via Gitea issues instead of markdown files
"""
import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from core.integrations.gitea_issues_client import GiteaIssuesClient

logger = logging.getLogger(__name__)


class DiscussionManager:
    """Manage agent-human discussions via Gitea issues"""
    
    def __init__(self, owner: str = "enterprise", repo: str = "rossicorp"):
        self.owner = owner
        self.repo = repo
        self.client = GiteaIssuesClient()
        self.discussion_label = "discussion"
        self.agent_label = "agent-response"
    
    async def create_discussion(
        self,
        title: str,
        initial_message: str,
        labels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Create a new discussion issue.
        
        Args:
            title: Discussion title (e.g., "Discussion: MCP Server Deployment")
            initial_message: Agent's initial response
            labels: Additional labels (discussion label auto-added)
        
        Returns:
            Issue data
        """
        # Ensure discussion label exists
        await self._ensure_labels_exist()
        
        # Build labels list
        issue_labels = [self.discussion_label]
        if labels:
            issue_labels.extend(labels)
        
        # Create issue
        issue = await self.client.create_issue(
            owner=self.owner,
            repo=self.repo,
            title=title,
            body=f"""## Agent Response

{initial_message}

---

**This is a discussion thread. Reply in comments to continue the conversation.**
""",
            labels=issue_labels
        )
        
        logger.info(f"Created discussion issue #{issue['number']}: {title}")
        
        return issue
    
    async def post_response(
        self,
        issue_number: int,
        response: str,
        mark_as_agent: bool = True
    ) -> None:
        """
        Post agent response as a comment on discussion issue.
        
        Args:
            issue_number: Discussion issue number
            response: Agent's response text
            mark_as_agent: Add agent marker to comment
        """
        comment_body = response
        
        if mark_as_agent:
            comment_body = f"""## 🤖 Agent Response

{response}

---
*Posted by AI Agent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        await self.client.add_comment(
            owner=self.owner,
            repo=self.repo,
            issue_number=issue_number,
            body=comment_body
        )
        
        logger.info(f"Posted response to discussion issue #{issue_number}")
    
    async def get_unread_user_comments(
        self,
        issue_number: int,
        since: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get new user comments since last agent response.
        
        Args:
            issue_number: Discussion issue number
            since: Only get comments after this time
        
        Returns:
            List of comment data
        """
        # Get all comments
        comments = await self.client.list_comments(
            owner=self.owner,
            repo=self.repo,
            issue_number=issue_number
        )
        
        # Filter comments
        unread = []
        for comment in comments:
            # Skip agent comments (contain agent marker)
            if "🤖 Agent Response" in comment.get('body', ''):
                continue
            
            # Filter by time if provided
            if since:
                created_at = datetime.fromisoformat(
                    comment['created_at'].replace('Z', '+00:00')
                )
                if created_at <= since:
                    continue
            
            unread.append(comment)
        
        return unread
    
    async def check_for_new_user_input(self) -> List[Dict[str, Any]]:
        """
        Check all open discussion issues for new user comments.
        
        Returns:
            List of issues with unread user comments
        """
        # Get open discussion issues
        issues = await self.client.list_issues(
            owner=self.owner,
            repo=self.repo,
            state="open",
            labels=[self.discussion_label]
        )
        
        issues_with_new_comments = []
        
        for issue in issues:
            # Get comments
            comments = await self.client.list_comments(
                owner=self.owner,
                repo=self.repo,
                issue_number=issue['number']
            )
            
            if not comments:
                continue
            
            # Find last agent comment
            last_agent_comment_time = None
            for comment in reversed(comments):
                if "🤖 Agent Response" in comment.get('body', ''):
                    last_agent_comment_time = datetime.fromisoformat(
                        comment['created_at'].replace('Z', '+00:00')
                    )
                    break
            
            # Check if there are user comments after last agent comment
            has_new_user_comments = False
            for comment in comments:
                if "🤖 Agent Response" in comment.get('body', ''):
                    continue  # Skip agent comments
                
                comment_time = datetime.fromisoformat(
                    comment['created_at'].replace('Z', '+00:00')
                )
                
                if last_agent_comment_time is None or comment_time > last_agent_comment_time:
                    has_new_user_comments = True
                    break
            
            if has_new_user_comments:
                issues_with_new_comments.append({
                    'issue': issue,
                    'unread_comments': await self.get_unread_user_comments(
                        issue['number'],
                        since=last_agent_comment_time
                    )
                })
        
        return issues_with_new_comments
    
    async def close_discussion(
        self,
        issue_number: int,
        summary: Optional[str] = None
    ) -> None:
        """
        Close a discussion issue with optional summary.
        
        Args:
            issue_number: Discussion issue number
            summary: Summary of discussion outcome
        """
        if summary:
            await self.post_response(
                issue_number=issue_number,
                response=f"""## Discussion Closed

{summary}

This discussion has been resolved and is now closed.
"""
            )
        
        await self.client.update_issue(
            owner=self.owner,
            repo=self.repo,
            issue_number=issue_number,
            state="closed"
        )
        
        logger.info(f"Closed discussion issue #{issue_number}")
    
    async def _ensure_labels_exist(self) -> None:
        """Ensure discussion and agent-response labels exist"""
        try:
            labels = await self.client.list_labels(
                owner=self.owner,
                repo=self.repo
            )
            
            label_names = [l['name'] for l in labels]
            
            # Create discussion label if missing
            if self.discussion_label not in label_names:
                await self.client.create_label(
                    owner=self.owner,
                    repo=self.repo,
                    name=self.discussion_label,
                    color="0075ca",
                    description="Agent-human discussion thread"
                )
            
            # Create agent-response label if missing
            if self.agent_label not in label_names:
                await self.client.create_label(
                    owner=self.owner,
                    repo=self.repo,
                    name=self.agent_label,
                    color="7057ff",
                    description="Response from AI agent"
                )
        
        except Exception as e:
            logger.warning(f"Failed to ensure labels exist: {e}")


# ========== MCP Tool Implementations ==========

async def create_discussion_impl(
    title: str,
    message: str,
    owner: str = "enterprise",
    repo: str = "rossicorp",
    labels: Optional[List[str]] = None
) -> str:
    """
    Create a new discussion thread in Gitea instead of a markdown file.
    
    Args:
        title: Discussion title (e.g., "Discussion: MCP Server Deployment")
        message: Agent's initial response
        owner: Repository owner
        repo: Repository name
        labels: Additional labels
    
    Returns:
        Discussion issue details
    
    Example:
        create_discussion(
            title="Discussion: MCP Server Deployment",
            message="Let me explain how MCP server deployment works..."
        )
    """
    try:
        manager = DiscussionManager(owner=owner, repo=repo)
        issue = await manager.create_discussion(
            title=title,
            initial_message=message,
            labels=labels
        )
        
        return f"""✅ Created discussion issue #{issue['number']}

**Title**: {title}
**URL**: {issue['html_url']}

You can reply to this discussion by adding comments to the issue.
I'll check for your responses and reply in the thread.
"""
    
    except Exception as e:
        logger.error(f"Failed to create discussion: {e}")
        return f"❌ Error creating discussion: {str(e)}"


async def check_discussion_updates_impl(
    owner: str = "enterprise",
    repo: str = "rossicorp"
) -> str:
    """
    Check for new user comments on open discussion issues.
    
    Args:
        owner: Repository owner
        repo: Repository name
    
    Returns:
        List of discussions with unread user comments
    
    Example:
        check_discussion_updates()
    """
    try:
        manager = DiscussionManager(owner=owner, repo=repo)
        updates = await manager.check_for_new_user_input()
        
        if not updates:
            return "No new discussion updates"
        
        result = [f"## New Discussion Updates ({len(updates)})"]
        
        for item in updates:
            issue = item['issue']
            comments = item['unread_comments']
            
            result.append(f"""
**Issue #{issue['number']}**: {issue['title']}
- URL: {issue['html_url']}
- New comments: {len(comments)}

Latest comments:
""")
            
            for comment in comments[-3:]:  # Show last 3 comments
                author = comment.get('user', {}).get('login', 'Unknown')
                body = comment.get('body', '')[:200]
                
                result.append(f"""
  - **{author}**: {body}{'...' if len(comment.get('body', '')) > 200 else ''}
""")
        
        return "\n".join(result)
    
    except Exception as e:
        logger.error(f"Failed to check discussion updates: {e}")
        return f"❌ Error checking updates: {str(e)}"


async def respond_to_discussion_impl(
    issue_number: int,
    response: str,
    owner: str = "enterprise",
    repo: str = "rossicorp"
) -> str:
    """
    Post agent response to a discussion issue.
    
    Args:
        issue_number: Discussion issue number
        response: Agent's response text
        owner: Repository owner
        repo: Repository name
    
    Returns:
        Confirmation message
    
    Example:
        respond_to_discussion(
            issue_number=125,
            response="Great question! Here's how it works..."
        )
    """
    try:
        manager = DiscussionManager(owner=owner, repo=repo)
        await manager.post_response(
            issue_number=issue_number,
            response=response
        )
        
        return f"✅ Posted response to discussion #{issue_number}"
    
    except Exception as e:
        logger.error(f"Failed to respond to discussion: {e}")
        return f"❌ Error responding to discussion: {str(e)}"


async def close_discussion_impl(
    issue_number: int,
    summary: Optional[str] = None,
    owner: str = "enterprise",
    repo: str = "rossicorp"
) -> str:
    """
    Close a discussion issue with optional summary.
    
    Args:
        issue_number: Discussion issue number
        summary: Summary of discussion outcome
        owner: Repository owner
        repo: Repository name
    
    Returns:
        Confirmation message
    
    Example:
        close_discussion(
            issue_number=125,
            summary="Resolved: MCP server will be deployed to ~/.rossicorp/mcp-servers/"
        )
    """
    try:
        manager = DiscussionManager(owner=owner, repo=repo)
        await manager.close_discussion(
            issue_number=issue_number,
            summary=summary
        )
        
        return f"✅ Closed discussion #{issue_number}"
    
    except Exception as e:
        logger.error(f"Failed to close discussion: {e}")
        return f"❌ Error closing discussion: {str(e)}"
