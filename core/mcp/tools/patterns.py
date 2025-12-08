"""
Pattern Search - Find code patterns across all historical work
"""

from typing import Any, Dict, List, Optional


async def search_patterns_impl(
    rag_service,
    query: str,
    limit: int = 10,
    project: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search for code patterns across all projects and conversations.
    
    Uses semantic search to find similar implementations.
    """
    # Build filters
    filters = {"type": "code_pattern"}
    if project:
        filters["project"] = project
    
    # Search RAG
    results = await rag_service.search(
        query=query,
        limit=limit,
        filters=filters
    )
    
    # Format results
    patterns = []
    for doc in results:
        patterns.append({
            "title": doc.metadata.get("title", "Code Pattern"),
            "project": doc.metadata.get("project", "Unknown"),
            "file_path": doc.metadata.get("file_path", ""),
            "language": doc.metadata.get("language", "python"),
            "relevance": doc.metadata.get("relevance_score", 0.0),
            "code": doc.content,
            "context": doc.metadata.get("context", ""),
            "usage_notes": doc.metadata.get("usage_notes", "")
        })
    
    return patterns
