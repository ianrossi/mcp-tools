# MCP Tools & Server

MCP server plus the tool implementations we reuse across projects (Gitea, git workflow, Docker deploys, RAG/pattern search, learnings, etc.). Everything is split out so agents/IDEs can pull capabilities without repo-specific scripts.

## What’s here (tooling snapshot)
- Gitea issue/PR flow: create/claim/list issues, labels/milestones, PR create/merge/comment.
- Git workflow helpers: worktrees, commit/push, clone/list repositories.
- Docker helpers: find free ports, deploy/inspect/list containers, generate compose snippets.
- RAG/patterns/learnings: semantic search across projects, capture sessions, tag best practices, query historical architecture/code reviews.
- Discussion/research/maintenance/monitoring helpers to keep work-in-progress threads organized.

## Layout
- `core/mcp/server.py` / `core/mcp/__main__.py`: MCP server wiring (`python -m core.mcp.server`).
- `core/mcp/tools/`: Individual tool implementations (Gitea, Docker, git workflow, RAG, patterns, research, etc.).
- `config/`: MCP client/server examples (Continue, Copilot).
- `config/mcp-server.example.env`: Copy to `.env` to set the env vars the server expects.
- `requirements.txt`: Python deps for the server/tooling.
- `packages/mcp_tools`: Facade for consumers that want a stable import path.
- `Dockerfile`: Slim runtime image for the MCP server.
- `.github/workflows/ci.yml`: Lint/typecheck/tests on push/PR.

## Configuration (env driven)
Set these before starting the server or the container:
- `GITEA_URL` and `GITEA_TOKEN`: URL/token for the Gitea instance.
- `OPENAI_API_KEY`: For embeddings and any OpenAI-backed tools.
- Optional stores: `DATABASE_URL` (Postgres), `REDIS_URL`, `QDRANT_URL`/`QDRANT_API_KEY`.
- Optional test override: `TEST_DATABASE_URL` (used by pytest; defaults to Postgres).

You can copy `config/mcp-server.example.env` to `.env` and edit values locally.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m core.mcp.server
```

## Run in Docker
Build the multi-stage image, then run with the credentials you need:
```bash
docker build -t mcp-tools .
docker run --rm -i \
  -e GITEA_URL=http://localhost:3001 \
  -e GITEA_TOKEN=$GITEA_TOKEN \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  mcp-tools
```

## Connect from Codex/Continue (MCP clients)
Point your MCP-aware client at the module entry point and pass env vars. Example Continue config snippet:
```json
{
  "mcpServers": [
    {
      "name": "rossicorp",
      "command": "python",
      "args": ["-m", "core.mcp.server"],
      "env": {
        "GITEA_URL": "http://localhost:3001",
        "GITEA_TOKEN": "${GITEA_TOKEN}",
        "OPENAI_API_KEY": "${OPENAI_API_KEY}"
      }
    }
  ]
}
```

Codex MCP runners can point to the same command or to the Docker image (`docker run ... mcp-tools`) and stream STDIO.
