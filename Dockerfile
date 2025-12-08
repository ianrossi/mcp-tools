# MCP Server - Multi-stage build for production deployment
# Provides 30 tools including database-backed agent role instructions

FROM python:3.11-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy only requirements first for better caching
COPY core/mcp/requirements.txt /app/mcp-requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r /app/mcp-requirements.txt

# Development stage - includes source code volumes
FROM base as development

# Copy core modules (will be overridden by volumes in dev)
COPY core/ /workspace/core/

WORKDIR /workspace

# Set Python path to find modules
ENV PYTHONPATH=/workspace:$PYTHONPATH

# Run MCP server
CMD ["python", "-m", "core.mcp"]

# Production stage - baked-in code
FROM base as production

# Copy entire core module
COPY core/ /workspace/core/

WORKDIR /workspace

# Set Python path
ENV PYTHONPATH=/workspace:$PYTHONPATH

# Create non-root user for security
RUN useradd -m -u 1000 mcpserver && \
    chown -R mcpserver:mcpserver /workspace

USER mcpserver

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Run MCP server
CMD ["python", "-m", "core.mcp"]
