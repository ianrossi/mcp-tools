# MCP Tools & Server

This repository hosts the RossiCorp MCP server and tool implementations (Gitea, RAG, Docker, Git workflow, etc.). It is split out so other services can consume MCP capabilities without dragging repo-specific scripts.

## Layout
- `server.py` / `__main__.py`: MCP server wiring.
- `tools/`: Individual tool implementations (Gitea, Docker, git workflow, RAG, patterns, etc.).
- `config/`: MCP configuration samples.
- `requirements.txt`: Python deps for the server/tooling.
- `packages/mcp_tools`: Thin facade for consumers that want a stable import path.

## Running (local)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m core.mcp.server
```

## Notes
- Configure Gitea access via `GITEA_URL` and `GITEA_TOKEN` env vars.
- RAG depends on the shared `core.rag` package if present; otherwise adjust imports or vendor the minimal pieces you need.
