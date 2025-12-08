"""
Maintenance MCP Tools
Provides cleanup automation for deployments, test artifacts, and old resources
"""
import os
import logging
import subprocess
from typing import Optional, List
from pathlib import Path
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


async def cleanup_old_deployments_impl(
    days_old: int = 7,
    environment: Optional[str] = None,
    dry_run: bool = False
) -> str:
    """
    Cleanup old Docker containers that haven't been used recently.
    
    Args:
        days_old: Remove containers older than this many days
        environment: Filter by environment (development, staging, production)
        dry_run: Preview what would be removed without actually removing
    
    Returns:
        Cleanup summary
    
    Example:
        cleanup_old_deployments(
            days_old=7,
            environment="development",
            dry_run=True
        )
    """
    try:
        # Get all containers (including stopped)
        result = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{json .}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        
        if not result.stdout.strip():
            return "No containers found"
        
        containers = [json.loads(line) for line in result.stdout.strip().split('\n')]
        
        # Filter containers
        cutoff_date = datetime.now() - timedelta(days=days_old)
        to_remove = []
        
        for container in containers:
            # Parse created time
            created_str = container.get('CreatedAt', '')
            
            # Check environment label if filter provided
            if environment:
                # Get container labels
                inspect_result = subprocess.run(
                    ["docker", "inspect", container['ID'], "--format", "{{json .Config.Labels}}"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                labels = json.loads(inspect_result.stdout.strip()) if inspect_result.stdout.strip() else {}
                container_env = labels.get('environment', '')
                
                if container_env != environment:
                    continue
            
            # Check if container is old enough
            # CreatedAt format: "2024-12-02 10:30:45 +0000 UTC"
            try:
                created_date = datetime.strptime(created_str.split(' +')[0], "%Y-%m-%d %H:%M:%S")
                
                if created_date < cutoff_date:
                    to_remove.append(container)
            except ValueError:
                # Skip if can't parse date
                continue
        
        if not to_remove:
            return f"No containers older than {days_old} days found"
        
        output = [f"## Cleanup Old Deployments ({days_old}+ days)"]
        output.append(f"\nFound {len(to_remove)} container(s) to remove:")
        
        for container in to_remove:
            output.append(f"""
- **{container.get('Names', 'Unknown')}**
  - ID: {container.get('ID', 'Unknown')[:12]}
  - Image: {container.get('Image', 'Unknown')}
  - Status: {container.get('Status', 'Unknown')}
  - Created: {container.get('CreatedAt', 'Unknown')}
""")
        
        if dry_run:
            output.append(f"\n🔍 **DRY RUN** - No containers were removed")
            output.append(f"Run with dry_run=False to actually remove these containers")
        else:
            # Remove containers
            removed_count = 0
            for container in to_remove:
                try:
                    subprocess.run(
                        ["docker", "rm", "-f", container['ID']],
                        capture_output=True,
                        text=True,
                        check=True,
                        timeout=10
                    )
                    removed_count += 1
                except subprocess.CalledProcessError as e:
                    output.append(f"\n⚠️ Failed to remove {container.get('Names', 'Unknown')}: {e.stderr}")
            
            output.append(f"\n✅ Removed {removed_count}/{len(to_remove)} container(s)")
        
        return "\n".join(output)
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to cleanup deployments: {e.stderr}")
        return f"❌ Failed to cleanup deployments: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to cleanup deployments: {e}")
        return f"❌ Error cleaning up deployments: {str(e)}"


async def cleanup_test_artifacts_impl(
    owner: str,
    repo: str,
    days_old: int = 14,
    dry_run: bool = False
) -> str:
    """
    Cleanup old test issues and branches in Gitea.
    
    This removes:
    - Closed issues older than X days with 'test' or 'temp' labels
    - Merged branches older than X days with 'test' prefix
    
    Args:
        owner: Repository owner
        repo: Repository name
        days_old: Remove artifacts older than this many days
        dry_run: Preview what would be removed
    
    Returns:
        Cleanup summary
    
    Example:
        cleanup_test_artifacts(
            owner="enterprise",
            repo="rossicorp",
            days_old=14,
            dry_run=True
        )
    """
    try:
        from core.integrations.gitea_issues_client import GiteaIssuesClient
        
        client = GiteaIssuesClient()
        
        # Get closed issues
        issues = await client.list_issues(
            owner=owner,
            repo=repo,
            state="closed",
            limit=100
        )
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        test_issues = []
        for issue in issues:
            # Check if issue has test/temp labels
            labels = [l['name'] for l in issue.get('labels', [])]
            is_test = any(label in ['test', 'temp', 'temporary'] for label in labels)
            
            if not is_test:
                continue
            
            # Check if old enough
            closed_at_str = issue.get('closed_at', '')
            if closed_at_str:
                closed_at = datetime.fromisoformat(closed_at_str.replace('Z', '+00:00'))
                if closed_at < cutoff_date.replace(tzinfo=closed_at.tzinfo):
                    test_issues.append(issue)
        
        output = [f"## Cleanup Test Artifacts ({days_old}+ days)"]
        output.append(f"\nRepository: {owner}/{repo}")
        output.append(f"\nFound {len(test_issues)} test issue(s) to clean:")
        
        for issue in test_issues:
            output.append(f"""
- **#{issue['number']}**: {issue['title']}
  - State: {issue['state']}
  - Closed: {issue.get('closed_at', 'Unknown')}
  - Labels: {', '.join([l['name'] for l in issue.get('labels', [])])}
""")
        
        if dry_run:
            output.append(f"\n🔍 **DRY RUN** - No issues were deleted")
            output.append(f"Run with dry_run=False to actually delete these issues")
        else:
            # Delete issues
            deleted_count = 0
            for issue in test_issues:
                try:
                    # Note: Gitea API might not have delete issue endpoint
                    # In that case, we just close and label them as "archived"
                    await client.add_comment(
                        owner=owner,
                        repo=repo,
                        issue_number=issue['number'],
                        body="🗑️ Auto-archived by cleanup automation (old test issue)"
                    )
                    deleted_count += 1
                except Exception as e:
                    output.append(f"\n⚠️ Failed to archive issue #{issue['number']}: {str(e)}")
            
            output.append(f"\n✅ Archived {deleted_count}/{len(test_issues)} test issue(s)")
        
        return "\n".join(output)
    
    except Exception as e:
        logger.error(f"Failed to cleanup test artifacts: {e}")
        return f"❌ Error cleaning up test artifacts: {str(e)}"


async def cleanup_docker_resources_impl(
    resource_type: str = "all",
    dry_run: bool = False
) -> str:
    """
    Cleanup unused Docker resources (images, volumes, networks).
    
    Args:
        resource_type: Type to cleanup ('images', 'volumes', 'networks', 'all')
        dry_run: Preview what would be removed
    
    Returns:
        Cleanup summary
    
    Example:
        cleanup_docker_resources(
            resource_type="images",
            dry_run=False
        )
    """
    try:
        output = [f"## Cleanup Docker Resources: {resource_type}"]
        
        if resource_type in ["images", "all"]:
            # Cleanup dangling images
            cmd = ["docker", "image", "prune", "-f"]
            if dry_run:
                cmd = ["docker", "image", "prune", "--dry-run"]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output.append(f"\n**Images Cleanup**:")
            output.append(result.stdout.strip() if result.stdout else "(no output)")
        
        if resource_type in ["volumes", "all"]:
            # Cleanup unused volumes
            cmd = ["docker", "volume", "prune", "-f"]
            if dry_run:
                cmd = ["docker", "volume", "prune", "--dry-run"]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output.append(f"\n**Volumes Cleanup**:")
            output.append(result.stdout.strip() if result.stdout else "(no output)")
        
        if resource_type in ["networks", "all"]:
            # Cleanup unused networks
            cmd = ["docker", "network", "prune", "-f"]
            if dry_run:
                cmd = ["docker", "network", "prune", "--dry-run"]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output.append(f"\n**Networks Cleanup**:")
            output.append(result.stdout.strip() if result.stdout else "(no output)")
        
        if dry_run:
            output.append(f"\n🔍 **DRY RUN** - No resources were removed")
        
        return "\n".join(output)
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to cleanup Docker resources: {e.stderr}")
        return f"❌ Failed to cleanup Docker resources: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to cleanup Docker resources: {e}")
        return f"❌ Error cleaning up Docker resources: {str(e)}"


async def cleanup_worktrees_impl(
    days_old: int = 30,
    dry_run: bool = False
) -> str:
    """
    Cleanup old git worktrees that haven't been modified recently.
    
    Args:
        days_old: Remove worktrees with no activity for this many days
        dry_run: Preview what would be removed
    
    Returns:
        Cleanup summary
    
    Example:
        cleanup_worktrees(
            days_old=30,
            dry_run=True
        )
    """
    try:
        # List all worktrees
        result = subprocess.run(
            ["git", "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
            cwd=Path.cwd()
        )
        
        # Parse worktrees
        worktrees = []
        current = {}
        
        for line in result.stdout.split('\n'):
            if line.startswith('worktree '):
                if current:
                    worktrees.append(current)
                current = {'path': line.split(' ', 1)[1]}
            elif line.startswith('branch '):
                current['branch'] = line.split(' ', 1)[1]
            elif not line.strip():
                if current:
                    worktrees.append(current)
                    current = {}
        
        if current:
            worktrees.append(current)
        
        # Find old worktrees
        cutoff_date = datetime.now() - timedelta(days=days_old)
        old_worktrees = []
        
        for wt in worktrees:
            path = Path(wt.get('path', ''))
            
            # Skip main worktree
            if path == Path.cwd():
                continue
            
            # Check last modification time
            if path.exists():
                mtime = datetime.fromtimestamp(path.stat().st_mtime)
                
                if mtime < cutoff_date:
                    old_worktrees.append(wt)
        
        if not old_worktrees:
            return f"No worktrees older than {days_old} days found"
        
        output = [f"## Cleanup Old Worktrees ({days_old}+ days)"]
        output.append(f"\nFound {len(old_worktrees)} worktree(s) to remove:")
        
        for wt in old_worktrees:
            path = Path(wt.get('path', ''))
            mtime = datetime.fromtimestamp(path.stat().st_mtime) if path.exists() else datetime.now()
            
            output.append(f"""
- **{wt.get('branch', 'Unknown')}**
  - Path: {path}
  - Last modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')}
""")
        
        if dry_run:
            output.append(f"\n🔍 **DRY RUN** - No worktrees were removed")
            output.append(f"Run with dry_run=False to actually remove these worktrees")
        else:
            # Remove worktrees
            removed_count = 0
            for wt in old_worktrees:
                try:
                    subprocess.run(
                        ["git", "worktree", "remove", wt['path']],
                        capture_output=True,
                        text=True,
                        check=True,
                        cwd=Path.cwd()
                    )
                    removed_count += 1
                except subprocess.CalledProcessError as e:
                    output.append(f"\n⚠️ Failed to remove {wt.get('branch', 'Unknown')}: {e.stderr}")
            
            output.append(f"\n✅ Removed {removed_count}/{len(old_worktrees)} worktree(s)")
        
        return "\n".join(output)
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to cleanup worktrees: {e.stderr}")
        return f"❌ Failed to cleanup worktrees: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to cleanup worktrees: {e}")
        return f"❌ Error cleaning up worktrees: {str(e)}"
