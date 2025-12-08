"""
Stub RAG service client.

If RAG_SERVICE_URL is set, this client will attempt best-effort HTTP calls;
otherwise it returns placeholder data so the MCP server can stay up in
environments without the RAG backend.
"""

import os
import uuid
import asyncio
from typing import Any, Dict, List, Optional

import httpx


class RAGService:
    """Minimal async RAG client shim."""

    def __init__(self) -> None:
        self.base_url = os.getenv("RAG_SERVICE_URL")
        self._client: Optional[httpx.AsyncClient] = None

    async def _ensure_client(self) -> Optional[httpx.AsyncClient]:
        if not self.base_url:
            return None
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=10)
        return self._client

    async def query(self, query: str, limit: int = 5, domain: str = "all", **_: Any) -> List[Dict[str, Any]]:
        client = await self._ensure_client()
        if client:
            try:
                resp = await client.post("/query", json={"query": query, "limit": limit, "domain": domain})
                resp.raise_for_status()
                return resp.json().get("results", [])
            except Exception:
                pass
        # Fallback placeholder
        return [
            {"content": "RAG service placeholder result", "metadata": {"domain": domain}, "score": 0.1},
        ]

    async def search(self, query: str, limit: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        client = await self._ensure_client()
        if client:
            try:
                resp = await client.post("/search", json={"query": query, "limit": limit, "filters": filters or {}})
                resp.raise_for_status()
                return resp.json().get("results", [])
            except Exception:
                pass
        return [
            {
                "content": "Search placeholder",
                "metadata": filters or {},
                "score": 0.1,
            }
        ]

    async def search_code_patterns(self, query: str, limit: int = 10, project: Optional[str] = None) -> List[Dict[str, Any]]:
        client = await self._ensure_client()
        if client:
            try:
                payload = {"query": query, "limit": limit, "project": project}
                resp = await client.post("/patterns", json=payload)
                resp.raise_for_status()
                return resp.json().get("results", [])
            except Exception:
                pass
        return [
            {"code": "# placeholder pattern", "file_path": "placeholder.py", "score": 0.05, "project": project or "unknown"}
        ]

    async def add_document(self, content: str, metadata: Optional[Dict[str, Any]] = None, doc_type: str = "generic") -> str:
        client = await self._ensure_client()
        if client:
            try:
                resp = await client.post(
                    "/documents",
                    json={"content": content, "metadata": metadata or {}, "doc_type": doc_type},
                )
                resp.raise_for_status()
                data = resp.json()
                return data.get("id") or data.get("document_id") or str(uuid.uuid4())
            except Exception:
                pass
        return str(uuid.uuid4())

    async def __aenter__(self) -> "RAGService":
        await self._ensure_client()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None


# Legacy alias for imports expecting core.rag.rag_service.RAGService
RAGServiceShim = RAGService
