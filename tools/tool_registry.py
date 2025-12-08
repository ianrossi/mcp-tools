"""
Tool Registry - Tool discovery and management
"""

from typing import Any, Dict, List, Optional
import json


async def find_tool_impl(
    db_conn,
    capability: str,
    language: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Find tools matching a capability description.
    
    Uses semantic matching on tool descriptions and capabilities.
    """
    async with db_conn.cursor() as cur:
        # Build query
        query = """
            SELECT 
                name, description, language, file_path,
                capabilities, usage_example, created_at
            FROM agent_tools
            WHERE 
                description ILIKE %s
                OR %s = ANY(capabilities)
        """
        params = [f"%{capability}%", capability]
        
        if language:
            query += " AND language = %s"
            params.append(language)
        
        query += " ORDER BY created_at DESC LIMIT 10"
        
        await cur.execute(query, params)
        rows = await cur.fetchall()
    
    # Format results
    tools = []
    for row in rows:
        tools.append({
            "name": row["name"],
            "description": row["description"],
            "language": row["language"],
            "file_path": row["file_path"],
            "capabilities": json.loads(row["capabilities"]) if row["capabilities"] else [],
            "usage_example": row["usage_example"],
            "created_at": row["created_at"].isoformat()
        })
    
    return tools


async def list_tools_impl(
    db_conn,
    category: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    List all tools in the registry.
    
    Optionally filtered by category (derived from capabilities).
    """
    async with db_conn.cursor() as cur:
        query = """
            SELECT 
                name, description, language, file_path,
                capabilities, created_at
            FROM agent_tools
            ORDER BY created_at DESC
        """
        
        await cur.execute(query)
        rows = await cur.fetchall()
    
    # Format and optionally filter by category
    tools = []
    for row in rows:
        caps = json.loads(row["capabilities"]) if row["capabilities"] else []
        
        # If category filter is specified, check if any capability matches
        if category and not any(category.lower() in cap.lower() for cap in caps):
            continue
        
        tools.append({
            "name": row["name"],
            "description": row["description"],
            "language": row["language"],
            "file_path": row["file_path"],
            "capabilities": caps,
            "created_at": row["created_at"].isoformat()
        })
    
    return tools
