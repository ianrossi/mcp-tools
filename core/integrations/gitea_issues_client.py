"""
Stubbed Gitea issues client for MCP tools/tests.
"""

from typing import Any, Dict, List, Optional


class GiteaIssuesClient:
    async def create_issue(
        self,
        owner: str = "enterprise",
        repo: str = "mcp-tools",
        title: str = "Test Issue",
        body: str = "",
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
        milestone: Optional[int] = None,
    ) -> Dict[str, Any]:
        return {
            "number": 42,
            "title": title,
            "state": "open",
            "html_url": f"http://gitea/{owner}/{repo}/issues/42",
            "labels": [{"name": l} for l in (labels or [])],
            "assignees": [{"login": a} for a in (assignees or [])],
            "milestone": {"id": milestone} if milestone else None,
        }

    async def list_issues(
        self,
        owner: str = "enterprise",
        repo: str = "mcp-tools",
        state: str = "open",
        labels: Optional[List[str]] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        return [
            {
                "number": 42,
                "title": "Test Issue",
                "state": state,
                "labels": [{"name": l} for l in (labels or ["bug"])],
                "assignees": [],
                "html_url": f"http://gitea/{owner}/{repo}/issues/42",
            }
        ][:limit]

    async def get_issue(self, owner: str, repo: str, issue_number: int) -> Dict[str, Any]:
        return {
            "number": issue_number,
            "title": "Test Issue",
            "state": "open",
            "body": "Test description",
            "milestone": {"id": 1, "title": "v1.0"},
        }

    async def update_issue(self, owner: str, repo: str, issue_number: int, **updates: Any) -> Dict[str, Any]:
        return {"number": issue_number, **updates}

    async def close_issue(self, owner: str, repo: str, issue_number: int) -> Dict[str, Any]:
        return {"number": issue_number, "state": "closed"}

    async def search_issues(self, owner: str, repo: str, query: str) -> List[Dict[str, Any]]:
        return [{"number": 42, "title": f"Match for {query}", "state": "open"}]

    async def add_comment(self, owner: str, repo: str, issue_number: int, body: str) -> Dict[str, Any]:
        return {"id": 1, "body": body}

    async def create_milestone(self, owner: str, repo: str, title: str, description: str = "", due_date: Optional[str] = None):
        return {"id": 1, "title": title, "state": "open", "due_on": due_date}

    async def list_milestones(self, owner: str, repo: str, state: str = "open"):
        return [{"id": 1, "title": "v1.0", "state": state}]

    async def update_milestone(self, owner: str, repo: str, milestone_id: int, **updates: Any):
        return {"id": milestone_id, **updates}

    async def close_milestone(self, owner: str, repo: str, milestone_id: int):
        return {"id": milestone_id, "state": "closed"}

    async def create_label(self, owner: str, repo: str, name: str, color: str, description: str = ""):
        return {"id": 1, "name": name, "color": color, "description": description}

    async def list_labels(self, owner: str, repo: str):
        return [{"id": 1, "name": "bug", "color": "#ff0000"}]
