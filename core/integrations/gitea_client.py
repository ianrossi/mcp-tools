"""
Stubbed async Gitea client used by MCP tools.
"""

from typing import Any, Dict, List, Optional


class _PR:
    def __init__(self, number: int = 1, title: str = "Test PR", state: str = "open"):
        self.number = number
        self.title = title
        self.state = state
        self.url = f"http://gitea/pr/{number}"
        self.mergeable = True


class _Repo:
    def __init__(self, full_name: str = "enterprise/mcp-tools"):
        self.full_name = full_name
        self.description = "stub repository"
        self.private = False
        self.default_branch = "main"
        self.clone_url = f"http://gitea/{full_name}.git"
        self.html_url = f"http://gitea/{full_name}"
        self.ssh_url = f"git@gitea:{full_name}.git"


class GiteaClient:
    async def create_pull_request(
        self,
        repo_owner: str = "enterprise",
        repo_name: str = "mcp-tools",
        title: str = "Test PR",
        body: str = "",
        head_branch: str = "feature",
        base_branch: str = "main",
        labels: Optional[List[str]] = None,
    ) -> _PR:
        return _PR(number=10, title=title, state="open")

    async def merge_pull_request(
        self,
        repo_owner: str,
        repo_name: str,
        pr_number: int,
        merge_method: str = "merge",
        delete_branch: bool = True,
    ) -> Dict[str, Any]:
        return {"merged": True, "pr_number": pr_number, "method": merge_method}

    async def list_pull_requests(self, owner: str = "enterprise", repo: str = "mcp-tools", state: str = "open") -> List[Dict[str, Any]]:
        return [{"number": 10, "title": "Test PR", "state": state}]

    async def create_repo(
        self,
        name: str,
        description: str = "",
        private: bool = False,
        auto_init: bool = True,
    ) -> _Repo:
        return _Repo(full_name=f"enterprise/{name}")

    async def list_repos(self, username: Optional[str] = None, repo_type: str = "owned") -> List[_Repo]:
        return [_Repo()]
