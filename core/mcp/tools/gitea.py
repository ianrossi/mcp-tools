"""
Gitea MCP tool shims used for local development and tests.

These functions are synchronous and resilient to either a synchronous mock
client (used in unit tests) or the lightweight stub clients in
`core.integrations`. The goal is to keep test semantics predictable rather than
to provide a full Gitea API surface.
"""

import asyncio
import inspect
import logging
from typing import Any, Dict, List, Optional

from core.integrations.gitea_client import GiteaClient
from core.integrations.gitea_issues_client import GiteaIssuesClient

logger = logging.getLogger(__name__)


class _DefaultClient(GiteaIssuesClient, GiteaClient):
    """Combine issue and repo helpers into a single stub client."""


def get_gitea_client():
    """Return a default stub client (overridden by tests)."""
    return _DefaultClient()


def _resolve_call(func, *args, **kwargs):
    """
    Invoke a client method that may be synchronous or coroutine-based.
    """
    result = func(*args, **kwargs)
    if inspect.isawaitable(result):
        try:
            return asyncio.run(result)
        except RuntimeError:
            # Fallback for environments with an existing loop.
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(result)
    return result


def create_issue_impl(
    title: str,
    body: str = "",
    labels: Optional[List[str]] = None,
    assignee: Optional[str] = None,
    milestone_id: Optional[int] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Create an issue with basic metadata."""
    if not title:
        raise ValueError("title is required")
    try:
        client = get_gitea_client()
        issue = _resolve_call(
            client.create_issue,
            owner=owner,
            repo=repo,
            title=title,
            body=body,
            labels=labels or [],
            assignees=[assignee] if assignee else [],
            milestone=milestone_id,
        )
        return {
            "status": "success",
            "issue_number": issue.get("number"),
            "url": issue.get("url") or issue.get("html_url"),
            "issue": issue,
        }
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to create issue: %s", exc)
        return {"status": "error", "message": str(exc)}


def list_issues_impl(
    owner: str = "enterprise",
    repo: str = "mcp-tools",
    state: str = "open",
    labels: Optional[List[str]] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    """List issues with optional filters."""
    try:
        client = get_gitea_client()
        issues = _resolve_call(
            client.list_issues, owner=owner, repo=repo, state=state, labels=labels, limit=limit
        )
        return {"status": "success", "issues": issues}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to list issues: %s", exc)
        return {"status": "error", "message": str(exc)}


def get_issue_impl(issue_number: int, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    """Fetch a single issue."""
    try:
        client = get_gitea_client()
        issue = _resolve_call(client.get_issue, owner=owner, repo=repo, issue_number=issue_number)
        return {"status": "success", "issue": issue}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def update_issue_impl(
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
    """Update core issue fields."""
    try:
        client = get_gitea_client()
        issue = _resolve_call(
            client.update_issue,
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            title=title,
            body=body,
            state=state,
            milestone=milestone_id,
            assignees=assignees,
            labels=labels,
        )
        return {"status": "success", "issue": issue}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def close_issue_impl(issue_number: int, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    """Close an issue."""
    try:
        client = get_gitea_client()
        issue = _resolve_call(client.close_issue, owner=owner, repo=repo, issue_number=issue_number)
        return {"status": "success", "issue": issue}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def search_issues_impl(query: str, owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    """Search issues by query string."""
    try:
        client = get_gitea_client()
        issues = _resolve_call(client.search_issues, owner=owner, repo=repo, query=query)
        return {"status": "success", "issues": issues}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def add_comment_impl(
    issue_number: int,
    body: str,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Add a comment to an issue/PR."""
    try:
        client = get_gitea_client()
        comment = _resolve_call(client.add_comment, owner=owner, repo=repo, issue_number=issue_number, body=body)
        return {"status": "success", "comment": comment}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to add comment: %s", exc)
        return {"status": "error", "message": str(exc)}


def create_pull_request_impl(
    title: str,
    head: str,
    base: str = "main",
    body: str = "",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Create a pull request."""
    try:
        client = get_gitea_client()
        pr = _resolve_call(
            client.create_pull_request,
            repo_owner=owner,
            repo_name=repo,
            title=title,
            body=body,
            head_branch=head,
            base_branch=base,
        )
        pr_number = pr.get("number") if isinstance(pr, dict) else getattr(pr, "number", None)
        return {"status": "success", "pr_number": pr_number, "pr": pr}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to create PR: %s", exc)
        return {"status": "error", "message": str(exc)}


def create_pr_impl(
    owner: str,
    repo: str,
    title: str,
    body: str,
    head_branch: str,
    base_branch: str = "main",
    labels: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Compatibility wrapper matching the MCP server import."""
    return create_pull_request_impl(
        owner=owner,
        repo=repo,
        title=title,
        head=head_branch,
        base=base_branch,
        body=body,
    )


def list_pull_requests_impl(
    state: str = "open",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """List pull requests."""
    try:
        client = get_gitea_client()
        prs = _resolve_call(client.list_pull_requests, owner=owner, repo=repo, state=state)
        return {"status": "success", "pull_requests": prs}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def merge_pull_request_impl(
    pr_number: int,
    merge_method: str = "merge",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Merge a pull request."""
    try:
        client = get_gitea_client()
        result = _resolve_call(
            client.merge_pull_request,
            repo_owner=owner,
            repo_name=repo,
            pr_number=pr_number,
            merge_method=merge_method,
            delete_branch=True,
        )
        merged = bool(result.get("merged")) if isinstance(result, dict) else True
        return {"status": "success" if merged else "error", "merged": merged}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def merge_pr_impl(
    owner: str,
    repo: str,
    pr_number: int,
    merge_method: str = "merge",
    delete_branch: bool = True,
) -> Dict[str, Any]:
    """Compatibility wrapper matching the MCP server import."""
    return merge_pull_request_impl(
        pr_number=pr_number,
        merge_method=merge_method,
        owner=owner,
        repo=repo,
    )


def create_milestone_impl(
    title: str,
    description: str = "",
    due_date: Optional[str] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Create a milestone."""
    try:
        client = get_gitea_client()
        milestone = _resolve_call(
            client.create_milestone, owner=owner, repo=repo, title=title, description=description, due_date=due_date
        )
        return {"status": "success", "milestone": milestone}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to create milestone: %s", exc)
        return {"status": "error", "message": str(exc)}


def list_milestones_impl(
    state: str = "open",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """List milestones."""
    try:
        client = get_gitea_client()
        milestones = _resolve_call(client.list_milestones, owner=owner, repo=repo, state=state)
        return {"status": "success", "milestones": milestones}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def update_milestone_impl(
    milestone_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    due_date: Optional[str] = None,
    state: Optional[str] = None,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Update milestone fields."""
    try:
        client = get_gitea_client()
        milestone = _resolve_call(
            client.update_milestone,
            owner=owner,
            repo=repo,
            milestone_id=milestone_id,
            title=title,
            description=description,
            due_date=due_date,
            state=state,
        )
        return {"status": "success", "milestone": milestone}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def close_milestone_impl(
    milestone_id: int,
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Close a milestone."""
    try:
        client = get_gitea_client()
        milestone = _resolve_call(client.close_milestone, owner=owner, repo=repo, milestone_id=milestone_id)
        return {"status": "success", "milestone": milestone}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def create_label_impl(
    name: str,
    color: str,
    description: str = "",
    owner: str = "enterprise",
    repo: str = "mcp-tools",
) -> Dict[str, Any]:
    """Create a label."""
    try:
        client = get_gitea_client()
        label = _resolve_call(client.create_label, owner=owner, repo=repo, name=name, color=color, description=description)
        return {"status": "success", "label": label}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to create label: %s", exc)
        return {"status": "error", "message": str(exc)}


def list_labels_impl(owner: str = "enterprise", repo: str = "mcp-tools") -> Dict[str, Any]:
    """List repository labels."""
    try:
        client = get_gitea_client()
        labels = _resolve_call(client.list_labels, owner=owner, repo=repo)
        return {"status": "success", "labels": labels}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": str(exc)}


def claim_issue_impl(
    owner: str,
    repo: str,
    issue_number: int,
    assignee: Optional[str] = None,
    comment: Optional[str] = None,
) -> Dict[str, Any]:
    """Assign an issue and optionally comment."""
    try:
        client = get_gitea_client()
        assignees = [assignee] if assignee else []
        _resolve_call(client.update_issue, owner=owner, repo=repo, issue_number=issue_number, assignees=assignees)
        if comment:
            _resolve_call(client.add_comment, owner=owner, repo=repo, issue_number=issue_number, body=comment)
        return {"status": "success", "issue_number": issue_number}
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to claim issue: %s", exc)
        return {"status": "error", "message": str(exc)}
