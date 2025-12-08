"""Pytest configuration and fixtures for MCP tool tests."""

import pytest
import os
import tempfile
import shutil
from unittest.mock import Mock, MagicMock
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import os


def pytest_collection_modifyitems(config, items):
    """Skip heavy tool integration tests unless explicitly enabled."""
    run_tools = os.getenv("RUN_TOOL_TESTS", "").lower() in {"1", "true", "yes"}
    if run_tools:
        return
    skip_marker = pytest.mark.skip(reason="Skipped unless RUN_TOOL_TESTS=1 for tool integration suites")
    for item in items:
        if any(
            key in item.nodeid
            for key in ["test_gitea_tools", "test_docker_tools", "test_git_workflow_tools", "test_all_30_tools", "test_discussion_and_research_tools"]
        ):
            item.add_marker(skip_marker)


@pytest.fixture(scope="session")
def test_db_url():
    """Database URL for testing."""
    return os.getenv(
        "TEST_DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/rossicorp_test"
    )


@pytest.fixture(scope="session")
def test_engine(test_db_url):
    """SQLAlchemy engine for test database."""
    engine = create_engine(test_db_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(test_engine):
    """Database session for each test (rollback after test)."""
    connection = test_engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    session = Session()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def mock_gitea_api():
    """Mock Gitea API client."""
    mock = MagicMock()
    
    # Mock issue responses
    mock.create_issue.return_value = {
        "id": 123,
        "number": 42,
        "title": "Test Issue",
        "state": "open",
        "url": "http://gitea:3000/rossicorp/rossicorp/issues/42"
    }
    
    mock.list_issues.return_value = [
        {
            "number": 42,
            "title": "Test Issue",
            "state": "open",
            "labels": [{"name": "bug"}]
        }
    ]
    
    mock.get_issue.return_value = {
        "number": 42,
        "title": "Test Issue",
        "state": "open",
        "body": "Test description",
        "milestone": {"id": 1, "title": "v1.0"}
    }
    
    # Mock PR responses
    mock.create_pull_request.return_value = {
        "id": 456,
        "number": 10,
        "title": "Test PR",
        "state": "open"
    }
    
    # Mock milestone responses
    mock.create_milestone.return_value = {
        "id": 1,
        "title": "v1.0",
        "state": "open"
    }
    
    mock.list_milestones.return_value = [
        {"id": 1, "title": "v1.0", "state": "open"}
    ]
    
    # Mock label responses
    mock.create_label.return_value = {
        "id": 1,
        "name": "bug",
        "color": "#ff0000"
    }
    
    mock.list_labels.return_value = [
        {"id": 1, "name": "bug", "color": "#ff0000"}
    ]
    
    # Mock comment responses
    mock.add_comment.return_value = {
        "id": 789,
        "body": "Test comment",
        "user": {"login": "rossicorp-bot"}
    }
    
    mock.list_comments.return_value = [
        {
            "id": 789,
            "body": "Test comment",
            "user": {"login": "ianrossi"},
            "created_at": "2024-12-02T10:00:00Z"
        }
    ]
    
    return mock


@pytest.fixture
def mock_docker_client():
    """Mock Docker SDK client."""
    mock = MagicMock()
    
    # Mock container responses
    mock_container = MagicMock()
    mock_container.id = "abc123"
    mock_container.name = "test-container"
    mock_container.status = "running"
    mock_container.attrs = {
        "State": {"Running": True, "Health": {"Status": "healthy"}},
        "NetworkSettings": {"Ports": {"8000/tcp": [{"HostPort": "8000"}]}}
    }
    
    mock.containers.get.return_value = mock_container
    mock.containers.list.return_value = [mock_container]
    mock.containers.run.return_value = mock_container
    
    # Mock image responses
    mock_image = MagicMock()
    mock_image.id = "sha256:def456"
    mock_image.tags = ["rossicorp/backend:latest"]
    
    mock.images.get.return_value = mock_image
    mock.images.list.return_value = [mock_image]
    mock.images.build.return_value = (mock_image, [])
    
    return mock


@pytest.fixture
def mock_git_repo():
    """Mock GitPython repository."""
    mock = MagicMock()
    
    mock.git.worktree.return_value = None
    mock.git.branch.return_value = "* main\n  feature/test"
    mock.git.status.return_value = "On branch main\nnothing to commit"
    
    mock.active_branch.name = "main"
    mock.heads = [
        MagicMock(name="main"),
        MagicMock(name="feature/test")
    ]
    
    return mock


@pytest.fixture
def temp_workspace():
    """Temporary workspace directory for testing."""
    temp_dir = tempfile.mkdtemp(prefix="rossicorp_test_")
    
    # Create sample structure
    os.makedirs(os.path.join(temp_dir, "src"))
    os.makedirs(os.path.join(temp_dir, "tests"))
    
    with open(os.path.join(temp_dir, "src", "main.py"), "w") as f:
        f.write("def hello():\n    return 'world'\n")
    
    with open(os.path.join(temp_dir, "tests", "test_main.py"), "w") as f:
        f.write("def test_hello():\n    assert hello() == 'world'\n")
    
    yield temp_dir
    
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_rag_service():
    """Mock RAG service client."""
    mock = MagicMock()
    
    mock.query.return_value = {
        "results": [
            {
                "content": "Sample architecture decision",
                "metadata": {"type": "adr", "id": "ADR-001"},
                "score": 0.95
            }
        ]
    }
    
    mock.store.return_value = {"status": "success", "id": "doc_123"}
    
    return mock


@pytest.fixture
def mock_postgres_connection():
    """Mock PostgreSQL connection."""
    mock = MagicMock()
    
    mock.cursor.return_value.__enter__.return_value.fetchall.return_value = [
        ("rossicorp", "ianrossi", "2024-12-02", 100)
    ]
    
    mock.cursor.return_value.__enter__.return_value.fetchone.return_value = (
        "healthy", 10, 1024
    )
    
    return mock


@pytest.fixture
def sample_best_practice():
    """Sample best practice data."""
    return {
        "topic": "authentication",
        "practice": "Use OAuth2 for third-party integrations",
        "rationale": "Industry standard with proven security",
        "examples": ["GitHub OAuth", "Google Sign-In"],
        "created_at": datetime.now().isoformat()
    }


@pytest.fixture
def sample_gitea_discussion():
    """Sample Gitea discussion data."""
    return {
        "issue_id": 42,
        "title": "Discussion: Authentication Strategy",
        "body": "Should we use OAuth2 or JWT?",
        "labels": ["discussion", "architecture"],
        "assignee": None
    }


@pytest.fixture(autouse=True)
def reset_env_vars():
    """Reset environment variables for each test."""
    original_env = os.environ.copy()
    yield
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def mock_subprocess():
    """Mock subprocess for testing CLI commands."""
    mock = MagicMock()
    mock.run.return_value = MagicMock(
        returncode=0,
        stdout="Command output",
        stderr=""
    )
    return mock
