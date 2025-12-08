# Multi-stage build for the MCP server.
# Final image runs `python -m core.mcp.server` with env-provided credentials.

FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps for building wheels (psycopg2, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --prefix /install -r requirements.txt


FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Runtime utilities (git used by git_workflow tool)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /install /usr/local

COPY core ./core
COPY config ./config
COPY packages ./packages
COPY requirements.txt README.md setup.py ./
RUN chown -R mcp:mcp /app

# Env-driven configuration. Optional DB/Redis/Qdrant URLs are read if set.
ENV GITEA_URL=http://localhost:3001 \
    GITEA_TOKEN= \
    OPENAI_API_KEY= \
    DATABASE_URL= \
    REDIS_URL= \
    QDRANT_URL= \
    QDRANT_API_KEY=

RUN addgroup --system mcp && adduser --system --ingroup mcp mcp
USER mcp

CMD ["python", "-m", "core.mcp.server"]
