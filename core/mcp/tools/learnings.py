"""
Learning Tools - Cross-conversation memory and learning capture
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
import json
import re


async def query_learnings_impl(
    rag_service,
    db_conn,
    query: str,
    limit: int = 5,
    min_relevance: float = 0.7
) -> List[Dict[str, Any]]:
    """
    Query learnings from across all conversations and projects.
    
    Uses semantic search via RAG to find relevant past learnings.
    """
    # Search RAG for relevant learnings
    results = await rag_service.search(
        query=query,
        limit=limit * 2,  # Get more candidates for filtering
        filters={"type": "learning"}
    )
    
    # Filter by relevance and format
    learnings = []
    for doc in results:
        relevance = doc.metadata.get("relevance_score", 0.0)
        if relevance < min_relevance:
            continue
        
        learning = {
            "title": doc.metadata.get("title", "Untitled Learning"),
            "created_at": doc.metadata.get("created_at", "Unknown"),
            "relevance": relevance,
            "context": doc.metadata.get("context", ""),
            "code": extract_code_from_content(doc.content),
            "language": doc.metadata.get("language", "python"),
            "insights": doc.metadata.get("insights", doc.content[:200])
        }
        learnings.append(learning)
        
        if len(learnings) >= limit:
            break
    
    return learnings


async def capture_session_impl(
    db_conn,
    rag_service,
    session_id: str,
    messages: List[Dict[str, str]],
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Capture a conversation session and extract learnings.
    
    This function:
    1. Stores conversation in database
    2. Extracts code blocks
    3. Identifies tools created
    4. Extracts key learnings
    5. Vectorizes everything for future RAG queries
    """
    timestamp = datetime.utcnow().isoformat()
    
    # Extract code blocks from messages
    code_blocks = []
    for msg in messages:
        if msg.get("role") == "assistant":
            blocks = extract_code_blocks(msg.get("content", ""))
            code_blocks.extend(blocks)
    
    # Detect tools created
    tools_created = detect_tools_from_code(code_blocks)
    
    # Generate summary
    summary = generate_session_summary(messages, code_blocks, tools_created)
    
    # Store session in database
    async with db_conn.cursor() as cur:
        await cur.execute("""
            INSERT INTO conversation_sessions (
                session_id, created_at, message_count, 
                code_blocks_count, summary, metadata
            ) VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (session_id) DO UPDATE SET
                message_count = EXCLUDED.message_count,
                code_blocks_count = EXCLUDED.code_blocks_count,
                summary = EXCLUDED.summary,
                metadata = EXCLUDED.metadata
        """, (
            session_id,
            timestamp,
            len(messages),
            len(code_blocks),
            summary,
            json.dumps(metadata)
        ))
        
        # Store individual messages
        for idx, msg in enumerate(messages):
            await cur.execute("""
                INSERT INTO conversation_messages (
                    session_id, message_index, role, content, created_at
                ) VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (session_id, message_index) DO NOTHING
            """, (
                session_id,
                idx,
                msg.get("role", "user"),
                msg.get("content", ""),
                timestamp
            ))
        
        await db_conn.commit()
    
    # Register tools in registry
    for tool in tools_created:
        async with db_conn.cursor() as cur:
            await cur.execute("""
                INSERT INTO agent_tools (
                    name, description, language, file_path,
                    capabilities, usage_example, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO NOTHING
            """, (
                tool["name"],
                tool["description"],
                tool["language"],
                tool["file_path"],
                json.dumps(tool["capabilities"]),
                tool["usage_example"],
                timestamp
            ))
            await db_conn.commit()
    
    # Vectorize and store in RAG
    for block in code_blocks:
        await rag_service.add_document(
            content=block["code"],
            metadata={
                "type": "code_block",
                "session_id": session_id,
                "language": block["language"],
                "created_at": timestamp,
                **metadata
            }
        )
    
    # Extract and store learnings
    learnings = extract_learnings_from_session(messages, code_blocks)
    for learning in learnings:
        await rag_service.add_document(
            content=learning["content"],
            metadata={
                "type": "learning",
                "session_id": session_id,
                "title": learning["title"],
                "created_at": timestamp,
                **metadata
            }
        )
    
    return {
        "timestamp": timestamp,
        "message_count": len(messages),
        "code_blocks_count": len(code_blocks),
        "tools_registered": len(tools_created),
        "learnings_count": len(learnings),
        "summary": summary
    }


def extract_code_from_content(content: str) -> str:
    """Extract first code block from content"""
    blocks = extract_code_blocks(content)
    return blocks[0]["code"] if blocks else ""


def extract_code_blocks(content: str) -> List[Dict[str, str]]:
    """Extract all code blocks from markdown content"""
    pattern = r"```(\w+)?\n(.*?)```"
    matches = re.findall(pattern, content, re.DOTALL)
    
    blocks = []
    for lang, code in matches:
        blocks.append({
            "language": lang or "text",
            "code": code.strip()
        })
    return blocks


def detect_tools_from_code(code_blocks: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    Detect tools/classes created in code blocks.
    
    Looks for class definitions, function definitions that look like tools.
    """
    tools = []
    
    for block in code_blocks:
        code = block["code"]
        language = block["language"]
        
        # Detect Python classes
        if language == "python":
            class_pattern = r"class\s+(\w+)(?:\(.*?\))?:"
            for match in re.finditer(class_pattern, code):
                class_name = match.group(1)
                
                # Extract docstring if present
                docstring_match = re.search(
                    r'"""(.*?)"""',
                    code[match.end():],
                    re.DOTALL
                )
                description = docstring_match.group(1).strip() if docstring_match else f"{class_name} class"
                
                tools.append({
                    "name": class_name,
                    "description": description,
                    "language": "python",
                    "file_path": f"generated/{class_name.lower()}.py",
                    "capabilities": extract_capabilities_from_code(code),
                    "usage_example": code[:200]
                })
    
    return tools


def extract_capabilities_from_code(code: str) -> List[str]:
    """Extract capabilities from code (method names, etc.)"""
    # Look for method definitions
    method_pattern = r"def\s+(\w+)\s*\("
    methods = re.findall(method_pattern, code)
    
    # Filter out private/dunder methods
    capabilities = [
        m for m in methods
        if not m.startswith("_")
    ]
    
    return capabilities[:10]  # Limit to top 10


def generate_session_summary(
    messages: List[Dict[str, str]],
    code_blocks: List[Dict[str, str]],
    tools_created: List[Dict[str, Any]]
) -> str:
    """Generate a summary of the session"""
    # Extract first user message as the goal
    first_user_msg = next(
        (m["content"] for m in messages if m.get("role") == "user"),
        "Unknown goal"
    )
    
    summary_parts = [
        f"Goal: {first_user_msg[:100]}",
        f"Code blocks: {len(code_blocks)}",
    ]
    
    if tools_created:
        tool_names = ", ".join([t["name"] for t in tools_created])
        summary_parts.append(f"Tools created: {tool_names}")
    
    return " | ".join(summary_parts)


def extract_learnings_from_session(
    messages: List[Dict[str, str]],
    code_blocks: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    """
    Extract key learnings from conversation.
    
    Looks for:
    - Explanations of complex concepts
    - Best practices mentioned
    - Decisions and rationale
    """
    learnings = []
    
    for msg in messages:
        if msg.get("role") == "assistant":
            content = msg.get("content", "")
            
            # Look for explanation patterns
            if any(keyword in content.lower() for keyword in [
                "here's how", "the key is", "important to", 
                "best practice", "recommended approach"
            ]):
                learnings.append({
                    "title": "Best Practice",
                    "content": content[:500]
                })
    
    return learnings[:5]  # Limit to top 5
