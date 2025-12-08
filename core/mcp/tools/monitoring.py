"""
Monitoring MCP Tools
Provides container monitoring, log access, health checks, and metrics
"""
import os
import logging
import subprocess
from typing import Optional, List, Dict, Any
from pathlib import Path
import json

logger = logging.getLogger(__name__)


async def get_container_logs_impl(
    container_name: str,
    tail: int = 100,
    follow: bool = False,
    since: Optional[str] = None
) -> str:
    """
    Get logs from a Docker container.
    
    Args:
        container_name: Container name or ID
        tail: Number of lines to return (default: 100)
        follow: Stream logs in real-time (default: False)
        since: Show logs since timestamp (e.g., "2024-12-02T10:00:00")
    
    Returns:
        Container logs
    
    Example:
        get_container_logs(
            container_name="rossicorp-api",
            tail=50
        )
    """
    try:
        cmd = ["docker", "logs", "--tail", str(tail)]
        
        if since:
            cmd.extend(["--since", since])
        
        if follow:
            cmd.append("--follow")
        
        cmd.append(container_name)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            timeout=10 if not follow else None
        )
        
        logs = result.stdout + result.stderr  # Docker logs can be in both stdout and stderr
        
        return f"""## Logs: {container_name}

```
{logs if logs else '(no logs)'}
```
"""
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to get container logs: {e.stderr}")
        return f"❌ Failed to get logs: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to get container logs: {e}")
        return f"❌ Error getting logs: {str(e)}"


async def get_service_metrics_impl(
    container_name: str
) -> str:
    """
    Get resource metrics for a container (CPU, memory, network, disk).
    
    Args:
        container_name: Container name or ID
    
    Returns:
        Resource usage metrics
    
    Example:
        get_service_metrics(
            container_name="rossicorp-api"
        )
    """
    try:
        # Get container stats (one-off, not streaming)
        result = subprocess.run(
            ["docker", "stats", "--no-stream", "--format", "{{json .}}", container_name],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        
        stats = json.loads(result.stdout.strip())
        
        return f"""## Metrics: {container_name}

**Resource Usage**:
- **CPU**: {stats.get('CPUPerc', 'N/A')}
- **Memory**: {stats.get('MemUsage', 'N/A')} ({stats.get('MemPerc', 'N/A')})
- **Network I/O**: {stats.get('NetIO', 'N/A')}
- **Block I/O**: {stats.get('BlockIO', 'N/A')}
- **PIDs**: {stats.get('PIDs', 'N/A')}

**Container Info**:
- Name: {stats.get('Name', container_name)}
- ID: {stats.get('ID', 'Unknown')}
"""
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to get metrics: {e.stderr}")
        return f"❌ Failed to get metrics: {e.stderr}"
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse metrics: {e}")
        return f"❌ Failed to parse metrics: {str(e)}"
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        return f"❌ Error getting metrics: {str(e)}"


async def check_health_impl(
    container_name: str,
    endpoint: Optional[str] = None
) -> str:
    """
    Check health status of a container.
    
    Args:
        container_name: Container name or ID
        endpoint: Optional HTTP endpoint to test (e.g., "/health")
    
    Returns:
        Health check results
    
    Example:
        check_health(
            container_name="rossicorp-api",
            endpoint="/api/health"
        )
    """
    try:
        # Get container inspect data
        result = subprocess.run(
            ["docker", "inspect", container_name],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        
        inspect_data = json.loads(result.stdout)[0]
        
        state = inspect_data.get('State', {})
        health = state.get('Health', {})
        
        status = state.get('Status', 'unknown')
        health_status = health.get('Status', 'none')
        
        output = [f"## Health Check: {container_name}"]
        output.append(f"\n**Container Status**: {status}")
        output.append(f"**Health Status**: {health_status}")
        
        if health_status != 'none':
            output.append(f"**Failing Streak**: {health.get('FailingStreak', 0)}")
            
            # Show last health check log
            logs = health.get('Log', [])
            if logs:
                last_check = logs[-1]
                output.append(f"\n**Last Health Check**:")
                output.append(f"- Exit Code: {last_check.get('ExitCode', 'N/A')}")
                output.append(f"- Output: {last_check.get('Output', 'N/A')[:200]}")
        
        # If endpoint provided, test HTTP health
        if endpoint and status == 'running':
            # Get container port mapping
            ports = inspect_data.get('NetworkSettings', {}).get('Ports', {})
            
            # Find first mapped port
            for container_port, host_bindings in ports.items():
                if host_bindings:
                    host_port = host_bindings[0].get('HostPort')
                    
                    # Test HTTP endpoint
                    import httpx
                    async with httpx.AsyncClient() as client:
                        try:
                            response = await client.get(
                                f"http://localhost:{host_port}{endpoint}",
                                timeout=5.0
                            )
                            output.append(f"\n**HTTP Health Check** ({endpoint}):")
                            output.append(f"- Status Code: {response.status_code}")
                            output.append(f"- Response Time: {response.elapsed.total_seconds():.3f}s")
                            output.append(f"- Status: {'✅ Healthy' if response.status_code == 200 else '❌ Unhealthy'}")
                        except Exception as e:
                            output.append(f"\n**HTTP Health Check** ({endpoint}): ❌ Failed")
                            output.append(f"- Error: {str(e)}")
                    
                    break
        
        return "\n".join(output)
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to check health: {e.stderr}")
        return f"❌ Failed to check health: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to check health: {e}")
        return f"❌ Error checking health: {str(e)}"


async def stream_logs_impl(
    container_name: str,
    duration: int = 60
) -> str:
    """
    Stream container logs in real-time for a specified duration.
    
    Args:
        container_name: Container name or ID
        duration: How long to stream logs (seconds)
    
    Returns:
        Streamed logs
    
    Example:
        stream_logs(
            container_name="rossicorp-api",
            duration=30
        )
    """
    try:
        result = subprocess.run(
            ["docker", "logs", "--follow", "--tail", "20", container_name],
            capture_output=True,
            text=True,
            timeout=duration
        )
        
        logs = result.stdout + result.stderr
        
        return f"""## Live Logs: {container_name} ({duration}s)

```
{logs if logs else '(no logs)'}
```
"""
    
    except subprocess.TimeoutExpired as e:
        # Expected - we set a timeout to stop streaming
        logs = e.stdout.decode() + e.stderr.decode() if e.stdout else "(stream ended)"
        
        return f"""## Live Logs: {container_name} ({duration}s)

```
{logs}
```
"""
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to stream logs: {e.stderr}")
        return f"❌ Failed to stream logs: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to stream logs: {e}")
        return f"❌ Error streaming logs: {str(e)}"


async def list_running_containers_impl() -> str:
    """
    List all running Docker containers with their status.
    
    Returns:
        List of running containers
    
    Example:
        list_running_containers()
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{json .}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        
        if not result.stdout.strip():
            return "No running containers"
        
        containers = [json.loads(line) for line in result.stdout.strip().split('\n')]
        
        output = [f"## Running Containers ({len(containers)})"]
        
        for container in containers:
            output.append(f"""
**{container.get('Names', 'Unknown')}**
- ID: {container.get('ID', 'Unknown')}
- Image: {container.get('Image', 'Unknown')}
- Status: {container.get('Status', 'Unknown')}
- Ports: {container.get('Ports', 'None')}
- Created: {container.get('CreatedAt', 'Unknown')}
""")
        
        return "\n".join(output)
    
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to list containers: {e.stderr}")
        return f"❌ Failed to list containers: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to list containers: {e}")
        return f"❌ Error listing containers: {str(e)}"
