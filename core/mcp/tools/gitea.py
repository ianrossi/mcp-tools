"""
Gitea MCP Tools
Provides issue tracking, PR management, and repository operations via MCP
"""
import os
import logging
from typing import Optional, List, Dict, Any
from core.integrations.gitea_issues_client import GiteaIssuesClient
from core.integrations.gitea_client import GiteaClient

logger = logging.getLogger(__name__)


def get_gitea_client():
    """Return a default Gitea client (can be patched in tests)."""
    class _Client(GiteaIssuesClient, GiteaClient):
        pass
    return _Client()


async def create_issue_impl(
    title: str,
    body: str = "",
    labels: Optional[List[str]] = None,
    assignee: Optional[str] = None,
    milestone_id: Optional[int] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools"
) -> Dict[str, Any]:
    """
    Create a new issue in Gitea.
    
    Args:
        owner: Repository owner (e.g., 'enterprise')
        repo: Repository name (e.g., 'rossicorp')
        title: Issue title
        body: Issue description (supports markdown)
        labels: List of label names (e.g., ['enhancement', 'P0'])
        assignees: List of usernames to assign
        milestone: Milestone ID number
    
    Returns:
        JSON string with issue details (number, url, state)
    
    Example:
        create_issue(
            owner="enterprise",
            repo="rossicorp",
            title="Add user authentication",
            body="## Requirements\\n- JWT tokens\\n- Password hashing",
            labels=["enhancement", "P0"]
        )
    """
    if not title:
        raise ValueError("title is required")
    try:
        client = get_gitea_client()
        issue = await client.create_issue(
            owner=owner,
            repo=repo,
            title=title,
            body=body,
            labels=labels or [],
            assignees=[assignee] if assignee else [],
            milestone=milestone_id
        )
        return {"status": "success", "issue_number": issue.get("number"), "url": issue.get("html_url"), "issue": issue}
    except Exception as e:
        logger.error(f"Failed to create issue: {e}")
        return {"status": "error", "message": str(e)}


async def claim_issue_impl(
    owner: str,
    repo: str,
    issue_number: int,
    assignee: Optional[str] = None,
    comment: Optional[str] = None
) -> str:
    """
    Claim an issue by assigning yourself and optionally adding a comment.
    
    Args:
        owner: Repository owner
        repo: Repository name
        issue_number: Issue number to claim
        assignee: Username to assign (defaults to API token user)
        comment: Optional comment when claiming (e.g., "Working on this")
    
    Returns:
        Confirmation message
    
    Example:
        claim_issue(
            owner="enterprise",
            repo="rossicorp",
            issue_number=125,
            comment="Starting work on this feature"
        )
    """
    try:
        client = get_gitea_client()
        assignees = [assignee] if assignee else []
        await client.update_issue(owner=owner, repo=repo, issue_number=issue_number, assignees=assignees)
        if comment:
            await client.add_comment(owner=owner, repo=repo, issue_number=issue_number, body=comment)
        return {"status": "success", "issue_number": issue_number}
    except Exception as e:
        logger.error(f"Failed to claim issue: {e}")
        return {"status": "error", "message": str(e)}


async def list_issues_impl(
    owner: str = "enterprise",
    repo: str = "mcp-tools",
    state: str = "open",
    labels: Optional[List[str]] = None,
    limit: int = 20
) -> Dict[str, Any]:
    """
    List issues in a repository with filtering.
    
    Args:
        owner: Repository owner
        repo: Repository name
        state: Issue state ('open', 'closed', 'all')
        labels: Filter by labels (e.g., ['P0', 'bug'])
        limit: Maximum number of issues to return
    
    Returns:
        Formatted list of issues
    
    Example:
        list_issues(
            owner="enterprise",
            repo="rossicorp",
            state="open",
            labels=["P0"]
        )
    """
    try:
        client = get_gitea_client()
        issues = await client.list_issues(owner=owner, repo=repo, state=state, labels=labels, limit=limit)
        return {"status": "success", "issues": issues}
    except Exception as e:
        logger.error(f"Failed to list issues: {e}")
        return {"status": "error", "message": str(e)}


async def create_pr_impl(
    owner: str,
    repo: str,
    title: str,
    body: str,
    head_branch: str,
    base_branch: str = "main",
    labels: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Create a pull request in Gitea.
    
    Args:
        owner: Repository owner
        repo: Repository name
        title: PR title
        body: PR description
        head_branch: Source branch (your changes)
        base_branch: Target branch (usually 'main')
        labels: List of label names
    
    Returns:
        PR details
    
    Example:
        create_pr(
            owner="enterprise",
            repo="rossicorp",
            title="Add authentication",
            body="Implements JWT authentication",
            head_branch="feature/auth",
            base_branch="main"
        )
    """
    try:
        client = get_gitea_client()
        pr = await client.create_pull_request(
            repo_owner=owner,
            repo_name=repo,
            title=title,
            body=body,
            head_branch=head_branch,
            base_branch=base_branch,
            labels=labels,
        )
        return {"status": "success", "pr_number": pr.number, "pr": {"number": pr.number, "state": pr.state}}
    except Exception as e:
        logger.error(f"Failed to create PR: {e}")
        return {"status": "error", "message": str(e)}


async def merge_pr_impl(
    owner: str,
    repo: str,
    pr_number: int,
    merge_method: str = "merge",
    delete_branch: bool = True
) -> Dict[str, Any]:
    """
    Merge a pull request.
    
    Args:
        owner: Repository owner
        repo: Repository name
        pr_number: PR number to merge
        merge_method: Merge strategy ('merge', 'rebase', 'squash')
        delete_branch: Delete source branch after merge
    
    Returns:
        Merge confirmation
    
    Example:
        merge_pr(
            owner="enterprise",
            repo="rossicorp",
            pr_number=42,
            merge_method="squash"
        )
    """
    try:
        client = get_gitea_client()
        result = await client.merge_pull_request(
            repo_owner=owner,
            repo_name=repo,
            pr_number=pr_number,
            merge_method=merge_method,
            delete_branch=delete_branch,
        )
        merged = isinstance(result, dict) and result.get("merged")
        return {"status": "success" if merged else "error", "merged": bool(merged)}
    except Exception as e:
        logger.error(f"Failed to merge PR: {e}")
        return {"status": "error", "message": str(e)}


async def add_comment_impl(
    owner: str,
    repo: str,
    issue_number: int,
    body: str
) -> Dict[str, Any]:
    """
    Add a comment to an issue or PR.
    
    Args:
        owner: Repository owner
        repo: Repository name
        issue_number: Issue or PR number
        body: Comment text (markdown supported)
    
    Returns:
        Confirmation message
    
    Example:
        add_comment(
            owner="enterprise",
            repo="rossicorp",
            issue_number=125,
            body="Updated implementation based on feedback"
        )
    """
    try:
        client = get_gitea_client()
        comment = await client.add_comment(owner=owner, repo=repo, issue_number=issue_number, body=body)
        return {"status": "success", "comment": comment}
    except Exception as e:
        logger.error(f"Failed to add comment: {e}")
        return {"status": "error", "message": str(e)}


# Compatibility helpers expected by tests (simple wrappers around above/clients)
async def get_issue_impl(issue_number: int, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        issue = await client.get_issue(owner=owner, repo=repo, issue_number=issue_number)
        return {"status": "success", "issue": issue}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def update_issue_impl(
    issue_number: int,
    title: Optional[str] = None,
    body: Optional[str] = None,
    state: Optional[str] = None,
    milestone_id: Optional[int] = None,
    labels: Optional[List[str]] = None,
    assignees: Optional[List[str]] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        issue = await client.update_issue(
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            title=title,
            description=body,
            due_date=None,
            state=state,
            milestone=milestone_id,
            assignees=assignees,
        )
        return {"status": "success", "issue": issue}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def close_issue_impl(issue_number: int, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        issue = await client.close_issue(owner=owner, repo=repo, issue_number=issue_number)
        return {"status": "success", "issue": issue}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def search_issues_impl(query: str, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        issues = await client.search_issues(owner=owner, repo=repo, query=query)
        return {"status": "success", "issues": issues}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def create_pull_request_impl(
    title: str,
    head: str,
    base: str = "main",
    body: str = "",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    return await create_pr_impl(owner=owner, repo=repo, title=title, body=body, head_branch=head, base_branch=base)


async def list_pull_requests_impl(state: str = "open", owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        prs = await client.list_pull_requests(owner=owner, repo=repo, state=state) if hasattr(client, "list_pull_requests") else []
        return {"status": "success", "pull_requests": prs}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def merge_pull_request_impl(pr_number: int, merge_method: str = "merge", owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    return await merge_pr_impl(owner=owner, repo=repo, pr_number=pr_number, merge_method=merge_method)


async def create_label_impl(name: str, color: str, description: str = "", owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        label = await client.create_label(owner=owner, repo=repo, name=name, color=color, description=description)
        return {"status": "success", "label": label}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def list_labels_impl(owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        labels = await client.list_labels(owner=owner, repo=repo)
        return {"status": "success", "labels": labels}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def create_milestone_impl(title: str, description: str = "", due_date: Optional[str] = None, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        milestone = await client.create_milestone(owner=owner, repo=repo, title=title, description=description, due_date=due_date)
        return {"status": "success", "milestone": milestone}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def list_milestones_impl(owner: str = "enterprise", repo: str = "mcp-tools", state: str = "open") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        milestones = await client.list_milestones(owner=owner, repo=repo, state=state)
        return {"status": "success", "milestones": milestones}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def update_milestone_impl(
    milestone_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    state: Optional[str] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        milestone = await client.update_milestone(owner=owner, repo=repo, milestone_id=milestone_id, title=title, description=description, due_date=due_date, state=state)
        return {"status": "success", "milestone": milestone}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def close_milestone_impl(milestone_id: int, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    try:
        client = get_gitea_client()
        milestone = await client.close_milestone(owner=owner, repo=repo, milestone_id=milestone_id)
        return {"status": "success", "milestone": milestone}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ========== Milestone Management ==========

async def create_milestone_impl(
    owner: str,
    repo: str,
    title: str,
    description: str = "",
    due_date: Optional[str] = None
) -> str:
    """
    Create a new milestone in Gitea.
    
    Args:
        owner: Repository owner (e.g., 'enterprise')
        repo: Repository name (e.g., 'rossicorp')
        title: Milestone title (e.g., "MVP Release", "Q1 2025")
        description: Milestone description (supports markdown)
        due_date: Due date in ISO 8601 format (e.g., "2025-12-31T23:59:59Z")
    
    Returns:
        JSON string with milestone details
    
    Example:
        create_milestone(
            owner="enterprise",
            repo="rossicorp",
            title="MVP Release",
            description="## Goals\\n- User auth\\n- API deployment",
            due_date="2025-12-31T23:59:59Z"
        )
    """
    try:
        client = GiteaIssuesClient()
        milestone = await client.create_milestone(
            owner=owner,
            repo=repo,
            title=title,
            description=description,
            due_date=due_date
        )
        
        return f"""✅ Created milestone #{milestone['id']}
Title: {milestone['title']}
State: {milestone['state']}
Due: {milestone.get('due_on', 'No due date')}
URL: {milestone.get('html_url', 'N/A')}"""
    
    except Exception as e:
        logger.error(f"Failed to create milestone: {e}")
        return f"❌ Error creating milestone: {str(e)}"


async def list_milestones_impl(
    owner: str,
    repo: str,
    state: str = "open"
) -> str:
    """
    List milestones in a repository.
    
    Args:
        owner: Repository owner
        repo: Repository name
        state: Milestone state ('open', 'closed', 'all')
    
    Returns:
        Formatted list of milestones
    
    Example:
        list_milestones(
            owner="enterprise",
            repo="rossicorp",
            state="open"
        )
    """
    try:
        client = GiteaIssuesClient()
        milestones = await client.list_milestones(
            owner=owner,
            repo=repo,
            state=state
        )
        
        if not milestones:
            return f"No {state} milestones found"
        
        result = [f"## {state.upper()} Milestones ({len(milestones)})"]
        for ms in milestones:
            due_str = ms.get('due_on', 'No due date')
            open_issues = ms.get('open_issues', 0)
            closed_issues = ms.get('closed_issues', 0)
            total = open_issues + closed_issues
            completion = (closed_issues / total * 100) if total > 0 else 0
            
            result.append(f"""
**{ms['title']}** (ID: {ms['id']})
- Progress: {closed_issues}/{total} issues ({completion:.0f}%)
- Due: {due_str}
- State: {ms['state']}
- Description: {ms.get('description', 'No description')[:100]}
""")
        
        return "\n".join(result)
    
    except Exception as e:
        logger.error(f"Failed to list milestones: {e}")
        return f"❌ Error listing milestones: {str(e)}"


async def update_milestone_impl(
    owner: str,
    repo: str,
    milestone_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    state: Optional[str] = None
) -> str:
    """
    Update a milestone.
    
    Args:
        owner: Repository owner
        repo: Repository name
        milestone_id: Milestone ID
        title: New title (optional)
        description: New description (optional)
        due_date: New due date in ISO 8601 format (optional)
        state: New state ('open' or 'closed') (optional)
    
    Returns:
        Confirmation message
    
    Example:
        update_milestone(
            owner="enterprise",
            repo="rossicorp",
            milestone_id=1,
            state="closed"
        )
    """
    try:
        client = GiteaIssuesClient()
        
        updates = {}
        if title: updates['title'] = title
        if description: updates['description'] = description
        if due_date: updates['due_on'] = due_date
        if state: updates['state'] = state
        
        milestone = await client.update_milestone(
            owner=owner,
            repo=repo,
            milestone_id=milestone_id,
            **updates
        )
        
        return f"✅ Updated milestone #{milestone_id}: {milestone['title']}"
    
    except Exception as e:
        logger.error(f"Failed to update milestone: {e}")
        return f"❌ Error updating milestone: {str(e)}"


async def delete_milestone_impl(
    owner: str,
    repo: str,
    milestone_id: int
) -> str:
    """
    Delete a milestone.
    
    Args:
        owner: Repository owner
        repo: Repository name
        milestone_id: Milestone ID
    
    Returns:
        Confirmation message
    
    Example:
        delete_milestone(
            owner="enterprise",
            repo="rossicorp",
            milestone_id=1
        )
    """
    try:
        client = GiteaIssuesClient()
        await client.delete_milestone(
            owner=owner,
            repo=repo,
            milestone_id=milestone_id
        )
        
        return f"✅ Deleted milestone #{milestone_id}"
    
    except Exception as e:
        logger.error(f"Failed to delete milestone: {e}")
        return f"❌ Error deleting milestone: {str(e)}"


# ========== Label Management ==========

async def create_label_impl(
    owner: str,
    repo: str,
    name: str,
    color: str = "cccccc",
    description: str = ""
) -> str:
    """
    Create a new label in Gitea.
    
    Args:
        owner: Repository owner
        repo: Repository name
        name: Label name (e.g., 'P0', 'enhancement', 'bug')
        color: Label color (hex without #) (e.g., 'ff0000' for red)
        description: Label description
    
    Returns:
        JSON string with label details
    
    Example:
        create_label(
            owner="enterprise",
            repo="rossicorp",
            name="P0",
            color="ff0000",
            description="Critical priority"
        )
    """
    try:
        client = GiteaIssuesClient()
        label = await client.create_label(
            owner=owner,
            repo=repo,
            name=name,
            color=color,
            description=description
        )
        
        return f"""✅ Created label '{label['name']}'
Color: #{label['color']}
Description: {label.get('description', 'No description')}"""
    
    except Exception as e:
        logger.error(f"Failed to create label: {e}")
        return f"❌ Error creating label: {str(e)}"


async def list_labels_impl(
    owner: str,
    repo: str
) -> str:
    """
    List all labels in a repository.
    
    Args:
        owner: Repository owner
        repo: Repository name
    
    Returns:
        Formatted list of labels
    
    Example:
        list_labels(
            owner="enterprise",
            repo="rossicorp"
        )
    """
    try:
        client = GiteaIssuesClient()
        labels = await client.list_labels(
            owner=owner,
            repo=repo
        )
        
        if not labels:
            return "No labels found"
        
        result = [f"## Repository Labels ({len(labels)})"]
        for label in labels:
            result.append(f"""
**{label['name']}** (ID: {label['id']})
- Color: #{label['color']}
- Description: {label.get('description', 'No description')}
""")
        
        return "\n".join(result)
    
    except Exception as e:
        logger.error(f"Failed to list labels: {e}")
        return f"❌ Error listing labels: {str(e)}"


async def add_labels_to_issue_impl(
    owner: str,
    repo: str,
    issue_number: int,
    label_ids: List[int]
) -> str:
    """
    Add labels to an issue.
    
    Args:
        owner: Repository owner
        repo: Repository name
        issue_number: Issue number
        label_ids: List of label IDs to add
    
    Returns:
        Confirmation message
    
    Example:
        add_labels_to_issue(
            owner="enterprise",
            repo="rossicorp",
            issue_number=125,
            label_ids=[1, 3, 5]
        )
    """
    try:
        client = GiteaIssuesClient()
        labels = await client.add_labels(
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            label_ids=label_ids
        )
        
        label_names = [l['name'] for l in labels]
        return f"✅ Added labels to issue #{issue_number}: {', '.join(label_names)}"
    
    except Exception as e:
        logger.error(f"Failed to add labels: {e}")
        return f"❌ Error adding labels: {str(e)}"


async def remove_label_from_issue_impl(
    owner: str,
    repo: str,
    issue_number: int,
    label_id: int
) -> str:
    """
    Remove a label from an issue.
    
    Args:
        owner: Repository owner
        repo: Repository name
        issue_number: Issue number
        label_id: Label ID to remove
    
    Returns:
        Confirmation message
    
    Example:
        remove_label_from_issue(
            owner="enterprise",
            repo="rossicorp",
            issue_number=125,
            label_id=3
        )
    """
    try:
        client = GiteaIssuesClient()
        await client.remove_label(
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            label_id=label_id
        )
        
        return f"✅ Removed label from issue #{issue_number}"
    
    except Exception as e:
        logger.error(f"Failed to remove label: {e}")
        return f"❌ Error removing label: {str(e)}"


async def update_issue_impl(
    owner: str,
    repo: str,
    issue_number: int,
    title: Optional[str] = None,
    body: Optional[str] = None,
    state: Optional[str] = None,
    milestone: Optional[int] = None,
    assignees: Optional[List[str]] = None,
    labels: Optional[List[int]] = None
) -> str:
    """
    Update an issue (title, body, state, milestone, assignees, labels).
    
    Args:
        owner: Repository owner
        repo: Repository name
        issue_number: Issue number
        title: New title (optional)
        body: New body (optional)
        state: New state ('open' or 'closed') (optional)
        milestone: Milestone ID to assign (optional)
        assignees: List of usernames to assign (optional)
        labels: List of label IDs to set (optional)
    
    Returns:
        Confirmation message
    
    Example:
        update_issue(
            owner="enterprise",
            repo="rossicorp",
            issue_number=125,
            milestone=1,
            labels=[1, 3],
            state="closed"
        )
    """
    try:
        client = GiteaIssuesClient()
        
        updates = {}
        if title: updates['title'] = title
        if body: updates['body'] = body
        if state: updates['state'] = state
        if milestone is not None: updates['milestone'] = milestone
        if assignees is not None: updates['assignees'] = assignees
        
        issue = await client.update_issue(
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            **updates
        )
        
        # Update labels separately if provided
        if labels is not None:
            await client.replace_labels(
                owner=owner,
                repo=repo,
                issue_number=issue_number,
                label_ids=labels
            )
        
        return f"✅ Updated issue #{issue_number}: {issue['title']}"
    
    except Exception as e:
        logger.error(f"Failed to update issue: {e}")
        return f"❌ Error updating issue: {str(e)}"
