"""
Enhanced RAG MCP Tools
Advanced knowledge management beyond basic search
"""
import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

logger = logging.getLogger(__name__)


async def store_decision_impl(
    title: str,
    context: str,
    decision: str,
    alternatives: Optional[List[str]] = None,
    consequences: Optional[List[str]] = None,
    tags: Optional[List[str]] = None
) -> str:
    """
    Store an architectural decision or important technical choice.
    
    Args:
        title: Decision title (e.g., "Use PostgreSQL for vector storage")
        context: Why this decision was needed
        decision: What was decided
        alternatives: Other options considered
        consequences: Implications of this choice
        tags: Tags for categorization (e.g., ['database', 'performance'])
    
    Returns:
        Confirmation with decision ID
    
    Example:
        store_decision(
            title="Use JWT for authentication",
            context="Need secure stateless auth for distributed services",
            decision="Implement JWT with RS256 signing",
            alternatives=["Session-based auth", "OAuth2 only"],
            consequences=["Must manage key rotation", "Stateless scalability"],
            tags=["security", "authentication"]
        )
    """
    try:
        from core.rag import RAGService
        
        rag = RAGService()
        
        # Create pattern documentnt
        adr_content = f"""# {title}

**Date**: {datetime.now().strftime('%Y-%m-%d')}

## Context
{context}

## Decision
{decision}

## Alternatives Considered
{chr(10).join(f"- {alt}" for alt in (alternatives or [])) if alternatives else "None documented"}

## Consequences
{chr(10).join(f"- {cons}" for cons in (consequences or [])) if consequences else "None documented"}

## Tags
{', '.join(tags or [])}
"""
        
        # Store in RAG
        metadata = {
            "type": "architectural_decision",
            "title": title,
            "tags": tags or [],
            "created_at": datetime.now().isoformat()
        }
        
        doc_id = await rag.add_document(
            content=adr_content,
            metadata=metadata,
            doc_type="decision"
        )
        
        return f"""✅ Stored architectural decision

Title: {title}
ID: {doc_id}
Tags: {', '.join(tags or [])}

This decision is now searchable via query_learnings() or query_architecture()
"""
    
    except Exception as e:
        logger.error(f"Failed to store decision: {e}")
        return f"❌ Error storing decision: {str(e)}"


async def query_architecture_impl(
    query: str,
    tags: Optional[List[str]] = None,
    limit: int = 5
) -> str:
    """
    Search architectural decisions and design documents.
    
    Args:
        query: Natural language question or keyword search
        tags: Filter by tags (e.g., ['database', 'api'])
        limit: Maximum results to return
    
    Returns:
        Relevant architectural decisions and design docs
    
    Example:
        query_architecture(
            query="How did we decide to handle authentication?",
            tags=["security"]
        )
    """
    try:
        from core.rag import RAGService
        
        rag = RAGService()
        
        # Search with type filter
        filter_metadata = {"type": "architectural_decision"}
        if tags:
            filter_metadata["tags"] = tags
        
        results = await rag.search(
            query=query,
            filters=filter_metadata,
            limit=limit
        )
        
        if not results:
            return f"No architectural decisions found for: {query}"
        
        output = [f"## Architectural Decisions ({len(results)} results)"]
        for result in results:
            metadata = result.get('metadata', {})
            output.append(f"""
### {metadata.get('title', 'Untitled')}
**Relevance**: {result.get('score', 0):.2f}
**Tags**: {', '.join(metadata.get('tags', []))}
**Date**: {metadata.get('created_at', 'N/A')}

{result.get('content', '')[:500]}...
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to query architecture: {e}")
        return f"❌ Error querying architecture: {str(e)}"


async def store_code_review_impl(
    file_path: str,
    review_type: str,
    findings: List[str],
    suggestions: List[str],
    severity: str = "medium"
) -> str:
    """
    Store code review findings for future reference.
    
    Args:
        file_path: File that was reviewed
        review_type: Type of review (security, performance, quality)
        findings: Issues found
        suggestions: Recommended improvements
        severity: Issue severity (low, medium, high, critical)
    
    Returns:
        Confirmation with review ID
    
    Example:
        store_code_review(
            file_path="core/auth.py",
            review_type="security",
            findings=["Passwords not hashed with salt", "No rate limiting"],
            suggestions=["Use bcrypt with random salt", "Add rate limiter middleware"],
            severity="high"
        )
    """
    try:
        from core.rag import RAGService
        
        rag = RAGService()
        
        review_content = f"""# Code Review: {file_path}

**Type**: {review_type}
**Severity**: {severity}
**Date**: {datetime.now().strftime('%Y-%m-%d')}

## Findings
{chr(10).join(f"- {f}" for f in findings)}

## Suggestions
{chr(10).join(f"- {s}" for s in suggestions)}
"""
        
        metadata = {
            "type": "code_review",
            "file_path": file_path,
            "review_type": review_type,
            "severity": severity,
            "created_at": datetime.now().isoformat()
        }
        
        doc_id = await rag.add_document(
            content=review_content,
            metadata=metadata,
            doc_type="code_review"
        )
        
        return f"""✅ Stored code review

File: {file_path}
Type: {review_type}
Severity: {severity}
Findings: {len(findings)}
ID: {doc_id}
"""
    
    except Exception as e:
        logger.error(f"Failed to store code review: {e}")
        return f"❌ Error storing code review: {str(e)}"


async def find_similar_code_impl(
    code_snippet: str,
    language: Optional[str] = None,
    limit: int = 5
) -> str:
    """
    Find similar code patterns across all projects.
    
    Args:
        code_snippet: Code to find similar examples of
        language: Programming language filter (e.g., 'python', 'typescript')
        limit: Maximum results to return
    
    Returns:
        Similar code snippets with context
    
    Example:
        find_similar_code(
            code_snippet="async def create_user(db, email, password):",
            language="python"
        )
    """
    try:
        from core.rag import RAGService
        
        rag = RAGService()
        
        # Search for similar code
        filter_metadata = {"type": "code"}
        if language:
            filter_metadata["language"] = language
        
        results = await rag.search(
            query=code_snippet,
            filters=filter_metadata,
            limit=limit
        )
        
        if not results:
            return "No similar code found"
        
        output = [f"## Similar Code Patterns ({len(results)} results)"]
        for result in results:
            metadata = result.get('metadata', {})
            output.append(f"""
### {metadata.get('file_path', 'Unknown file')}
**Similarity**: {result.get('score', 0):.2f}
**Language**: {metadata.get('language', 'N/A')}
**Project**: {metadata.get('project', 'N/A')}

```{metadata.get('language', '')}
{result.get('content', '')[:300]}
```
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to find similar code: {e}")
        return f"❌ Error finding similar code: {str(e)}"


async def query_best_practices_impl(
    topic: str,
    language: Optional[str] = None
) -> str:
    """
    Query captured best practices and patterns.
    
    Args:
        topic: Topic to search (e.g., "error handling", "database queries")
        language: Filter by programming language
    
    Returns:
        Best practices and patterns from past work
    
    Example:
        query_best_practices(
            topic="API error handling",
            language="python"
        )
    """
    try:
        from core.rag import RAGService
        
        rag = RAGService()
        
        # Search for best practices
        filter_metadata = {"type": "best_practice"}
        if language:
            filter_metadata["language"] = language
        
        results = await rag.search(
            query=topic,
            filters=filter_metadata,
            limit=5
        )
        
        if not results:
            return f"No best practices found for: {topic}"
        
        output = [f"## Best Practices: {topic}"]
        for result in results:
            metadata = result.get('metadata', {})
            output.append(f"""
### {metadata.get('title', 'Untitled')}
**Context**: {metadata.get('context', 'N/A')}
**Language**: {metadata.get('language', 'N/A')}

{result.get('content', '')}
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to query best practices: {e}")
        return f"❌ Error querying best practices: {str(e)}"


async def tag_document_impl(
    doc_id: str,
    tags: List[str]
) -> str:
    """
    Add tags to an existing document for better organization.
    
    Args:
        doc_id: Document ID to tag
        tags: List of tags to add
    
    Returns:
        Confirmation message
    
    Example:
        tag_document(
            doc_id="doc-12345",
            tags=["security", "authentication", "high-priority"]
        )
    """
    try:
        from core.rag import RAGService
        from core.database.db import get_db_connection
        
        async with get_db_connection() as conn:
            # Update document metadata
            await conn.execute(
                """
                UPDATE rag_documents
                SET metadata = jsonb_set(
                    COALESCE(metadata, '{}'::jsonb),
                    '{tags}',
                    $1::jsonb
                )
                WHERE id = $2
                """,
                json.dumps(tags),
                doc_id
            )
        
        return f"""✅ Tagged document {doc_id}
Tags added: {', '.join(tags)}
"""
    
    except Exception as e:
        logger.error(f"Failed to tag document: {e}")
        return f"❌ Error tagging document: {str(e)}"
