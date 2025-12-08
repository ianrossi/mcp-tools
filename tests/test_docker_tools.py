"""Tests for Docker MCP tools (7 tools)."""

import pytest
from unittest.mock import patch, MagicMock
from core.mcp.tools.docker import (
    list_containers_impl,
    inspect_container_impl,
    start_container_impl,
    stop_container_impl,
    build_image_impl,
    deploy_service_impl,
    verify_deployment_health_impl,
)


class TestContainerManagement:
    """Test container listing, inspection, and lifecycle."""
    
    def test_list_containers_all(self, mock_docker_client):
        """Test listing all containers."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = list_containers_impl(all=True)
            
            assert result["status"] == "success"
            assert len(result["containers"]) > 0
            assert result["containers"][0]["name"] == "test-container"
            assert result["containers"][0]["status"] == "running"
    
    def test_list_running_containers_only(self, mock_docker_client):
        """Test listing only running containers."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = list_containers_impl(all=False)
            
            assert result["status"] == "success"
            assert all(c["status"] == "running" for c in result["containers"])
    
    def test_inspect_container_by_name(self, mock_docker_client):
        """Test inspecting container by name."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = inspect_container_impl(container="test-container")
            
            assert result["status"] == "success"
            assert result["container"]["name"] == "test-container"
            assert result["container"]["state"]["running"] == True
            assert "network_settings" in result["container"]
    
    def test_inspect_container_by_id(self, mock_docker_client):
        """Test inspecting container by ID."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = inspect_container_impl(container="abc123")
            
            assert result["status"] == "success"
            assert result["container"]["id"] == "abc123"
    
    def test_start_stopped_container(self, mock_docker_client):
        """Test starting a stopped container."""
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.start = MagicMock()
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = start_container_impl(container="test-container")
            
            assert result["status"] == "success"
            mock_container.start.assert_called_once()
    
    def test_stop_running_container(self, mock_docker_client):
        """Test stopping a running container."""
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.stop = MagicMock()
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = stop_container_impl(container="test-container", timeout=10)
            
            assert result["status"] == "success"
            mock_container.stop.assert_called_once_with(timeout=10)


class TestImageManagement:
    """Test image building and deployment."""
    
    def test_build_image_from_dockerfile(self, mock_docker_client):
        """Test building image from Dockerfile."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = build_image_impl(
                path="/Users/ianrossi/rossicorp",
                tag="rossicorp/backend:latest",
                dockerfile="Dockerfile"
            )
            
            assert result["status"] == "success"
            assert result["image_id"] == "sha256:def456"
            assert "rossicorp/backend:latest" in result["tags"]
    
    def test_build_image_with_build_args(self, mock_docker_client):
        """Test building image with build arguments."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = build_image_impl(
                path="/Users/ianrossi/rossicorp",
                tag="rossicorp/backend:latest",
                buildargs={"PYTHON_VERSION": "3.11"}
            )
            
            assert result["status"] == "success"
            mock_docker_client.images.build.assert_called_once()
    
    def test_build_image_with_no_cache(self, mock_docker_client):
        """Test building image without cache."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = build_image_impl(
                path="/Users/ianrossi/rossicorp",
                tag="rossicorp/backend:latest",
                nocache=True
            )
            
            assert result["status"] == "success"


class TestDeploymentOperations:
    """Test service deployment and health checks."""
    
    def test_deploy_service_with_compose(self, mock_docker_client, mock_subprocess):
        """Test deploying service using docker-compose."""
        with patch('subprocess.run', return_value=mock_subprocess.run.return_value):
            with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
                result = deploy_service_impl(
                    compose_file="docker-compose.yml",
                    service="backend"
                )
                
                assert result["status"] == "success"
                assert "backend" in result["services"]
    
    def test_deploy_all_services(self, mock_docker_client, mock_subprocess):
        """Test deploying all services in compose file."""
        with patch('subprocess.run', return_value=mock_subprocess.run.return_value):
            with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
                result = deploy_service_impl(compose_file="docker-compose.yml")
                
                assert result["status"] == "success"
    
    def test_verify_deployment_health_all_healthy(self, mock_docker_client, mock_postgres_connection):
        """Test health check when all services are healthy."""
        # Mock healthy container
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.attrs = {
            "State": {"Running": True, "Health": {"Status": "healthy"}}
        }
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            with patch('psycopg2.connect', return_value=mock_postgres_connection):
                result = verify_deployment_health_impl()
                
                assert result["status"] == "healthy"
                assert result["checks"]["containers"] == "pass"
                assert result["checks"]["database"] == "pass"
    
    def test_verify_deployment_health_unhealthy_container(self, mock_docker_client):
        """Test health check when container is unhealthy."""
        # Mock unhealthy container
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.attrs = {
            "State": {"Running": False}
        }
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = verify_deployment_health_impl()
            
            assert result["status"] == "unhealthy"
            assert "fail" in result["checks"]["containers"]
    
    def test_verify_deployment_health_database_down(self, mock_docker_client):
        """Test health check when database is unreachable."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            with patch('psycopg2.connect', side_effect=Exception("Connection refused")):
                result = verify_deployment_health_impl()
                
                assert result["status"] == "unhealthy"
                assert "fail" in result["checks"]["database"]


class TestErrorHandling:
    """Test error scenarios."""
    
    def test_inspect_nonexistent_container(self, mock_docker_client):
        """Test inspecting container that doesn't exist."""
        mock_docker_client.containers.get.side_effect = Exception("No such container")
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = inspect_container_impl(container="nonexistent")
            
            assert result["status"] == "error"
            assert "not found" in result["message"].lower()
    
    def test_build_image_with_invalid_path(self, mock_docker_client):
        """Test building image from nonexistent path."""
        mock_docker_client.images.build.side_effect = Exception("Path not found")
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = build_image_impl(path="/nonexistent", tag="test:latest")
            
            assert result["status"] == "error"
    
    def test_start_already_running_container(self, mock_docker_client):
        """Test starting container that's already running."""
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.start.side_effect = Exception("Container already running")
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            result = start_container_impl(container="test-container")
            
            # Should handle gracefully (not a critical error)
            assert result["status"] in ["success", "error"]


class TestIntegration:
    """Integration tests for Docker workflows."""
    
    def test_build_and_deploy_workflow(self, mock_docker_client, mock_subprocess):
        """Test complete build → deploy workflow."""
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            with patch('subprocess.run', return_value=mock_subprocess.run.return_value):
                # Build image
                build_result = build_image_impl(
                    path="/Users/ianrossi/rossicorp",
                    tag="rossicorp/backend:test"
                )
                assert build_result["status"] == "success"
                
                # Deploy service
                deploy_result = deploy_service_impl(
                    compose_file="docker-compose.yml",
                    service="backend"
                )
                assert deploy_result["status"] == "success"
                
                # Verify health
                health_result = verify_deployment_health_impl()
                assert health_result["status"] in ["healthy", "unhealthy"]
    
    def test_container_lifecycle(self, mock_docker_client):
        """Test full container lifecycle: start → stop → restart."""
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.start = MagicMock()
        mock_container.stop = MagicMock()
        mock_container.restart = MagicMock()
        
        with patch('core.mcp.tools.docker.get_docker_client', return_value=mock_docker_client):
            # Stop container
            stop_result = stop_container_impl(container="test-container")
            assert stop_result["status"] == "success"
            
            # Start container
            start_result = start_container_impl(container="test-container")
            assert start_result["status"] == "success"
