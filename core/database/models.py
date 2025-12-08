"""
Minimal in-memory models to satisfy MCP tooling tests.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class AgentRole:
    role_name: str
    instructions: str
    responsibilities: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    category: str = "general"
    is_mandatory: bool = True
