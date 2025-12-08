"""
Lightweight RAG client shim.

This repo relies on an external RAG service; the shim provides a minimal async
interface so the MCP server and tests can run without the service present.
"""

from .service import RAGService  # noqa: F401

__all__ = ["RAGService"]
