"""
Research-Driven Best Practices
Store best practices AFTER researching and testing, not in isolation
"""
import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

logger = logging.getLogger(__name__)


async def research_best_practice_impl(
    topic: str,
    context: str,
    sources: Optional[List[str]] = None
) -> str:
    """
    Research best practices from authoritative sources on the Internet.
    
    This is STEP 1: Before storing a best practice, research what's already known.
    
    Args:
        topic: Topic to research (e.g., "JWT authentication", "Docker multi-stage builds")
        context: Why we need this (e.g., "Building authentication system")
        sources: Specific sources to check (e.g., ["https://auth0.com", "OWASP"])
    
    Returns:
        Research summary with sources
    
    Example:
        research_best_practice(
            topic="JWT authentication security",
            context="Building user authentication for microservices",
            sources=["https://auth0.com/blog/jwt-best-practices", "OWASP JWT Cheatsheet"]
        )
    """
    try:
        import httpx
        
        # Default authoritative sources if none provided
        default_sources = [
            f"https://www.google.com/search?q={topic.replace(' ', '+')}+best+practices",
            f"https://stackoverflow.com/search?q={topic.replace(' ', '+')}",
        ]
        
        search_sources = sources or default_sources
        
        output = [f"## Research: {topic}"]
        output.append(f"\n**Context**: {context}")
        output.append(f"\n**Sources Consulted**:")
        
        findings = []
        
        for source_url in search_sources[:5]:  # Limit to 5 sources
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(source_url, timeout=10.0, follow_redirects=True)
                    
                    if response.status_code == 200:
                        # Extract key information (simplified - real implementation would parse HTML/JSON)
                        content_preview = response.text[:500]
                        
                        findings.append({
                            "source": source_url,
                            "status": "✅ Accessible",
                            "preview": content_preview
                        })
                    else:
                        findings.append({
                            "source": source_url,
                            "status": f"⚠️ HTTP {response.status_code}",
                            "preview": ""
                        })
            
            except Exception as e:
                findings.append({
                    "source": source_url,
                    "status": f"❌ Error: {str(e)[:50]}",
                    "preview": ""
                })
        
        for finding in findings:
            output.append(f"""
**{finding['source']}**
- Status: {finding['status']}
""")
        
        output.append(f"""
---

**Next Steps**:
1. Review the sources above
2. Extract key practices
3. Test them in isolated environment
4. If successful, store with store_validated_practice()
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to research best practice: {e}")
        return f"❌ Error researching: {str(e)}"


async def store_validated_practice_impl(
    topic: str,
    practice: str,
    language: Optional[str] = None,
    context: Optional[str] = None,
    research_sources: Optional[List[str]] = None,
    test_results: Optional[Dict[str, Any]] = None,
    alternatives_considered: Optional[List[Dict[str, str]]] = None,
    status: str = "experimental",
    version: str = "1.0"
) -> str:
    """
    Store a validated best practice AFTER researching and testing.
    
    This is the FINAL STEP after:
    1. research_best_practice() - Found authoritative sources
    2. Manual testing - Verified it works
    
    Args:
        topic: Practice topic (e.g., "JWT Authentication")
        practice: The actual practice/pattern
        language: Programming language (if applicable)
        context: When to use this
        research_sources: URLs of authoritative sources consulted
        test_results: Results from testing (security score, performance, etc.)
        alternatives_considered: Other approaches and why rejected
        status: 'experimental', 'proven', or 'deprecated'
        version: Version number (increment when updated)
    
    Returns:
        Confirmation with practice ID
    
    Example:
        store_validated_practice(
            topic="JWT Authentication with RS256",
            practice="Use RS256 for JWT signing, rotate keys every 90 days",
            language="python",
            context="Microservices with distributed auth",
            research_sources=[
                "https://auth0.com/blog/jwt-best-practices",
                "https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheatsheet.html"
            ],
            test_results={
                "security_score": 9.5,
                "performance_ms": 10,
                "tests_passed": ["test_token_validation", "test_expiry", "test_tampering"]
            },
            alternatives_considered=[
                {
                    "approach": "HS256 (symmetric)",
                    "reason_rejected": "Symmetric key means all services need same secret"
                },
                {
                    "approach": "OAuth2 only",
                    "reason_rejected": "Too complex for internal microservices"
                }
            ],
            status="proven",
            version="2.0"
        )
    """
    try:
        from core.database.session import get_db
        
        db = next(get_db())
        
        # Create practice document
        practice_data = {
            "topic": topic,
            "practice": practice,
            "language": language,
            "context": context,
            "research_sources": research_sources or [],
            "test_results": test_results or {},
            "alternatives_considered": alternatives_considered or [],
            "status": status,
            "version": version,
            "created_at": datetime.now().isoformat(),
            "last_validated": datetime.now().isoformat()
        }
        
        # Store in database
        result = db.execute(
            """
            INSERT INTO best_practices (
                topic, language, practice, examples, tags,
                upvotes, downvotes, source, created_at, updated_at,
                metadata
            ) VALUES (
                $1, $2, $3, '[]'::jsonb, $4::text[], 0, 0, $5, NOW(), NOW(),
                $6::jsonb
            ) RETURNING id
            """,
            topic,
            language,
            practice,
            [status, version],
            json.dumps(research_sources or []),
            json.dumps(practice_data)
        )
        
        practice_id = result.fetchone()[0]
        
        return f"""✅ Stored validated best practice

**Topic**: {topic}
**ID**: {practice_id}
**Status**: {status} (version {version})
**Language**: {language or 'N/A'}

**Research Sources**: {len(research_sources or [])} consulted
**Test Results**: {len(test_results or {})} metrics recorded
**Alternatives Considered**: {len(alternatives_considered or [])}

This practice is now searchable and will be suggested for similar use cases.
"""
    
    except Exception as e:
        logger.error(f"Failed to store validated practice: {e}")
        return f"❌ Error storing practice: {str(e)}"


async def update_practice_status_impl(
    practice_id: int,
    new_status: str,
    reason: str
) -> str:
    """
    Update status of a best practice (e.g., from 'experimental' to 'proven' or 'deprecated').
    
    Args:
        practice_id: Practice ID
        new_status: New status ('experimental', 'proven', 'deprecated')
        reason: Why status changed
    
    Returns:
        Confirmation message
    
    Example:
        update_practice_status(
            practice_id=123,
            new_status="proven",
            reason="Used in production for 6 months, no issues, 99.9% uptime"
        )
    """
    try:
        from core.database.session import get_db
        
        db = next(get_db())
        
        # Update status
        db.execute(
            """
            UPDATE best_practices
            SET 
                tags = array_append(array_remove(tags, $2), $3),
                metadata = jsonb_set(
                    COALESCE(metadata, '{}'::jsonb),
                    '{status_history}',
                    COALESCE(metadata->'status_history', '[]'::jsonb) || 
                    jsonb_build_object(
                        'status', $3,
                        'reason', $4,
                        'changed_at', $5
                    )::jsonb
                ),
                updated_at = NOW()
            WHERE id = $1
            """,
            practice_id,
            'experimental' if new_status != 'experimental' else 'proven',  # Remove old status
            new_status,
            reason,
            datetime.now().isoformat()
        )
        
        return f"""✅ Updated practice #{practice_id} status

**New Status**: {new_status}
**Reason**: {reason}

Status change has been recorded in practice history.
"""
    
    except Exception as e:
        logger.error(f"Failed to update practice status: {e}")
        return f"❌ Error updating practice: {str(e)}"


async def compare_practices_impl(
    topic: str,
    practices: List[str]
) -> str:
    """
    Compare multiple approaches to solve the same problem.
    
    Use this to evaluate alternatives before settling on a best practice.
    
    Args:
        topic: Problem to solve
        practices: List of approaches to compare
    
    Returns:
        Comparison matrix
    
    Example:
        compare_practices(
            topic="User authentication",
            practices=[
                "JWT with RS256",
                "JWT with HS256",
                "Session-based auth",
                "OAuth2"
            ]
        )
    """
    try:
        output = [f"## Practice Comparison: {topic}"]
        output.append(f"\n**Approaches to evaluate**:")
        
        for i, practice in enumerate(practices, 1):
            output.append(f"{i}. {practice}")
        
        output.append(f"""
---

**Evaluation Criteria**:
1. Security
2. Performance
3. Scalability
4. Complexity
5. Maintainability

**Next Steps**:
1. Research each approach (use research_best_practice())
2. Test each in isolated environment
3. Benchmark results
4. Choose winner and store with store_validated_practice()
""")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to compare practices: {e}")
        return f"❌ Error comparing practices: {str(e)}"
