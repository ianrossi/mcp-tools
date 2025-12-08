"""Stub integrations (e.g., Gitea)."""

from .gitea_client import GiteaClient  # noqa: F401
from .gitea_issues_client import GiteaIssuesClient  # noqa: F401

__all__ = ["GiteaClient", "GiteaIssuesClient"]
