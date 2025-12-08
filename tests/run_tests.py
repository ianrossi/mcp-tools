"""Test runner script for MCP tools test suite.

Runs all tests with coverage reporting and generates detailed output.
"""

import subprocess
import sys
import os


def main():
    """Run comprehensive MCP tool tests."""
    
    print("=" * 80)
    print("🧪 ROSS ICORP MCP TOOLS TEST SUITE")
    print("=" * 80)
    print()
    
    # Ensure we're in the project root
    project_root = "/Users/ianrossi/rossicorp"
    os.chdir(project_root)
    
    # Test configuration
    test_commands = [
        {
            "name": "Gitea Tools (16 tools)",
            "path": "core/mcp/tests/test_gitea_tools.py",
            "expected_tests": 30
        },
        {
            "name": "Docker Tools (7 tools)",
            "path": "core/mcp/tests/test_docker_tools.py",
            "expected_tests": 20
        },
        {
            "name": "Git Workflow Tools (10 tools)",
            "path": "core/mcp/tests/test_git_workflow_tools.py",
            "expected_tests": 25
        },
        {
            "name": "Discussion & Research Tools (8 tools)",
            "path": "core/mcp/tests/test_discussion_and_research_tools.py",
            "expected_tests": 20
        },
    ]
    
    total_tests = sum(cmd["expected_tests"] for cmd in test_commands)
    
    print(f"📊 Expected Tests: {total_tests}")
    print(f"🎯 Coverage Target: >80%")
    print()
    
    # Run tests with pytest
    pytest_args = [
        "pytest",
        "-v",  # Verbose
        "--cov=core/mcp/tools",  # Coverage for MCP tools
        "--cov-report=term-missing",  # Show missing lines
        "--cov-report=html:htmlcov",  # HTML report
        "--tb=short",  # Short traceback
        "core/mcp/tests/"
    ]
    
    print("🚀 Running tests...")
    print()
    
    result = subprocess.run(pytest_args, capture_output=False)
    
    print()
    print("=" * 80)
    if result.returncode == 0:
        print("✅ ALL TESTS PASSED")
    else:
        print("❌ SOME TESTS FAILED")
    print("=" * 80)
    print()
    print("📄 Coverage report: htmlcov/index.html")
    print()
    
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
