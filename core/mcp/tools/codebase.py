"""
Codebase Search - Semantic search across all historical projects
"""

import os
import logging
from typing import Any, Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


async def search_all_projects_impl(
    rag_service,
    query: str,
    limit: int = 10,
    file_types: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """
    Semantic search across ALL projects from all time.
    
    This is the most comprehensive search - finds relevant code from
    any project you've ever worked on.
    """
    # Build filters
    filters = {"type": "code"}
    if file_types:
        filters["file_extension"] = file_types
    
    # Search RAG
    results = await rag_service.search(
        query=query,
        limit=limit,
        filters=filters
    )
    
    # Format results
    code_chunks = []
    for doc in results:
        code_chunks.append({
            "project": doc.metadata.get("project", "Unknown"),
            "filename": doc.metadata.get("filename", "unknown"),
            "file_path": doc.metadata.get("file_path", ""),
            "language": doc.metadata.get("language", "text"),
            "relevance": doc.metadata.get("relevance_score", 0.0),
            "code": doc.content,
            "last_modified": doc.metadata.get("last_modified", "Unknown")
        })
    
    return code_chunks


async def search_current_project_impl(
    query: str,
    file_types: Optional[List[str]] = None,
    exclude_dirs: Optional[List[str]] = None,
    limit: int = 10
) -> str:
    """
    Search the current project codebase using semantic search.
    
    Unlike search_all_projects which searches across all historical projects,
    this tool searches ONLY the current workspace for fast, focused results.
    
    Args:
        query: Search query (e.g., "authentication implementation", "database connection")
        file_types: File extensions to include (e.g., ["py", "ts", "js"])
        exclude_dirs: Directories to exclude (e.g., ["node_modules", ".venv", "dist"])
        limit: Maximum number of results to return (default: 10)
    
    Returns:
        Formatted search results with file paths and code snippets
    
    Example:
        search_current_project(
            query="JWT token validation",
            file_types=["py"],
            exclude_dirs=[".venv", "tests"]
        )
    """
    try:
        from core.rag.rag_service import RAGService
        
        # Get current workspace root
        workspace_root = os.getcwd()
        
        # Build filters
        filters = {
            "project": os.path.basename(workspace_root),
            "workspace_root": workspace_root
        }
        
        # Initialize RAG service
        rag_service = RAGService()
        
        # Perform semantic search
        results = await rag_service.query(
            query=query,
            limit=limit,
            filters=filters
        )
        
        if not results or len(results) == 0:
            return f"No results found for query: '{query}'"
        
        # Format results
        output = [f"## Search Results: '{query}' ({len(results)} matches)\n"]
        
        for i, result in enumerate(results, 1):
            file_path = result.get('metadata', {}).get('file_path', 'Unknown')
            content = result.get('content', '')
            score = result.get('score', 0.0)
            
            # Apply file type filter if provided
            if file_types:
                file_ext = Path(file_path).suffix.lstrip('.')
                if file_ext not in file_types:
                    continue
            
            # Apply exclude_dirs filter if provided
            if exclude_dirs:
                if any(excluded in file_path for excluded in exclude_dirs):
                    continue
            
            output.append(f"""
### {i}. {file_path} (relevance: {score:.2f})

```
{content[:500]}{'...' if len(content) > 500 else ''}
```
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to search current project: {e}")
        return f"❌ Error searching current project: {str(e)}"


async def find_definition_impl(
    symbol: str,
    file_types: Optional[List[str]] = None
) -> str:
    """
    Find the definition of a function, class, or variable in the current project.
    
    Args:
        symbol: Symbol name to find (e.g., "User", "authenticate_user", "db_session")
        file_types: File extensions to search (e.g., ["py", "ts"])
    
    Returns:
        File path and line number where symbol is defined
    
    Example:
        find_definition(
            symbol="UserModel",
            file_types=["py"]
        )
    """
    try:
        # Search for definition patterns
        patterns = [
            f"class {symbol}",
            f"def {symbol}",
            f"function {symbol}",
            f"const {symbol} =",
            f"let {symbol} =",
            f"var {symbol} ="
        ]
        
        query = " OR ".join(patterns)
        
        results = await search_current_project_impl(
            query=query,
            file_types=file_types,
            limit=5
        )
        
        return results
    
    except Exception as e:
        logger.error(f"Failed to find definition: {e}")
        return f"❌ Error finding definition: {str(e)}"


async def find_usages_impl(
    symbol: str,
    file_types: Optional[List[str]] = None,
    limit: int = 20
) -> str:
    """
    Find all usages of a function, class, or variable in the current project.
    
    Args:
        symbol: Symbol name to find usages of
        file_types: File extensions to search
        limit: Maximum number of usages to return
    
    Returns:
        List of files and locations where symbol is used
    
    Example:
        find_usages(
            symbol="UserModel",
            file_types=["py"]
        )
    """
    try:
        results = await search_current_project_impl(
            query=symbol,
            file_types=file_types,
            limit=limit
        )
        
        return results
    
    except Exception as e:
        logger.error(f"Failed to find usages: {e}")
        return f"❌ Error finding usages: {str(e)}"
