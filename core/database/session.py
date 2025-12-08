"""
Stubbed database session.

Provides a minimal SQLAlchemy-like interface backed by in-memory data so tests
and the MCP server can run without a real database.
"""

from typing import Iterator, List

from .models import AgentRole


class _Query:
    def __init__(self, data: List[AgentRole]):
        self._data = data
        self._filters = []

    def filter(self, condition):
        # condition is a lambda on AgentRole
        self._filters.append(condition)
        return self

    def first(self):
        for item in self._data:
            if all(cond(item) for cond in self._filters):
                return item
        return None


class _Session:
    def __init__(self):
        self._roles = _seed_roles()

    def query(self, model):
        if model is AgentRole:
            return _Query(self._roles)
        return _Query([])

    def close(self):
        return None


def _seed_roles() -> List[AgentRole]:
    roles = [
        ("Product Manager", "Define acceptance criteria, manage backlog, and validate roadmap alignment.", "strategic"),
        ("QA Engineer", "Write failing tests first, define test strategy, and ensure coverage targets.", "quality"),
        ("Code Reviewer", "Review code changes, enforce standards, and verify tests exist and pass.", "quality"),
        ("Security Analyst", "Scan for vulnerabilities, review sensitive code, and enforce security best practices.", "security"),
        ("Backend Developer", "Deliver backend services and APIs.", "delivery"),
        ("Frontend Developer", "Deliver UI with accessible components.", "delivery"),
        ("System Architect", "Define system architecture and key patterns.", "architecture"),
        ("DevOps Engineer", "Own CI/CD, observability, and runtime hygiene.", "platform"),
        ("Infrastructure Engineer", "Manage infra, IaC, and environments.", "platform"),
        ("Tech Lead", "Guide technical direction and unblock the team.", "leadership"),
        ("UX Designer", "Own user flows and usability.", "design"),
        ("Performance Engineer", "Ensure latency/throughput targets.", "performance"),
        ("SRE", "Reliability, incident response, and SLOs.", "reliability"),
    ]
    return [
        AgentRole(
            role_name=name,
            instructions=instr,
            responsibilities=["Placeholder responsibility"],
            constraints=["Placeholder constraint"],
            category=category,
            is_mandatory=True,
        )
        for name, instr, category in roles
    ]


def get_db() -> Iterator[_Session]:
    """Yield an in-memory session."""
    session = _Session()
    try:
        yield session
    finally:
        session.close()
