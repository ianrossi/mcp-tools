"""
RossiCorp MCP Server - System-wide installation
"""
from setuptools import setup, find_packages

setup(
    name="rossicorp-mcp",
    version="1.0.0",
    description="RossiCorp MCP Server - AI agent tools for development workflow",
    author="RossiCorp",
    packages=find_packages(exclude=["tests", "config", ".github"]),
    package_dir={"": "."},
    install_requires=[
        "httpx>=0.24.0",
        "python-dotenv>=1.0.0",
        "sqlalchemy>=2.0.0",
        "psycopg2-binary>=2.9.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "rossicorp-mcp=core.mcp.server:main",
        ],
    },
    python_requires=">=3.11",
)
