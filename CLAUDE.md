# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture

This is a **supervisor/sub-agent** AI agent platform built with FastAPI + DeepAgents + LangGraph.

- **`main.py`** — Entry point. Starts the main FastAPI server (port 8002) with a web UI.
- **`app/server.py`** — FastAPI app assembly: mounts static files and includes the router.
- **`app/routes.py`** — HTTP + WebSocket routes: login page (`/login`), login API (`POST /api/login`), home page (auth-gated via JS redirect), file downloads from `agent_data/output/` (auth required), and the `/ws/chat` WebSocket for streaming (auth required).
- **`app/auth.py`** — JWT authentication: token creation/verification, password hashing (SHA-256), `require_auth` FastAPI dependency for HTTP routes, `require_auth_ws` for WebSocket. Default credentials: `admin` / `admin123`, overridable via `AUTH_USERNAME`, `AUTH_PASSWORD`, `JWT_SECRET` env vars.
- **`app/web.py`** — Template loader for `agent.html` and `login.html`.
- **`app/agent_runtime.py`** — The core. Creates a supervisor agent that delegates to two async sub-agents (`researcher` and `summarizer`) via Agent Protocol. Handles streaming response blocks over WebSocket.
- **`base_server.py`** — Generic factory (`create_agent_app()`) for building Agent Protocol services with SQLite-backed thread/run state management.
- **`research_server.py`** — Research assistant sub-agent (port 2024). Uses Gemini, `deepagents`, with tools for web search, page fetch, and time.
- **`summary_server.py`** — Summary sub-agent (port 2023). Same pattern as researcher but specialized for summarizing webpages, docs, repos.
- **`local_mcp.py`** — Tool definitions: `tavily_search`, `fetch_webpage_content`, `get_current_datetime`, `execute_command`, `send_notification`, `get_machine_info`.
- **`agent_data/AGENTS.md`** — Behavioral rules for sub-agents (output only to `agent_data/output/`, file link format, etc.).

The supervisor routes user requests to the appropriate sub-agent based on intent. Sub-agents run as standalone FastAPI services communicating via the Agent Protocol (threads/runs API). The Web UI streams agent output in real-time using collapsible blocks.

## Commands

```bash
# Start sub-agent services (required first)
uv run uvicorn summary_server:app --port 2023
uv run uvicorn research_server:app --port 2024

# Start main web server
uv run main.py

# Export requirements and build Docker image
uv export --format requirements-txt --no-dev --no-hashes -o requirements.txt
docker build -t my_agent .
```

## Environment

- `GOOGLE_API_KEY` — Gemini API key (used by both sub-agents and supervisor)
- `TAVILY_API_KEY` — Tavily search API key
- `AUTH_USERNAME` — Web UI login username (default: `admin`)
- `AUTH_PASSWORD` — Web UI login password (default: `admin123`)
- `JWT_SECRET` — JWT signing secret (default: hardcoded, set in production)
