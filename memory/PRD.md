# AI Memory System - PRD

## Original Problem Statement
Build a full-stack AI memory system with visual execution tracing, similar to n8n. Extended with developer dashboard, API integration, and CLI/MCP hook for Claude Code & Emergent.

## Architecture
- **Frontend**: React + React Flow + Shadcn UI + Tailwind CSS (3 pages: Chat, Dashboard, Docs)
- **Backend**: FastAPI (Python) with V1 API endpoints
- **Database**: MongoDB + Redis (supervisor-managed)
- **AI**: OpenAI GPT-4o-mini via Emergent LLM key
- **Integration**: MCP server + CLI tool + REST API

## What's Been Implemented

### Phase 1 — Core Platform
- Chat Interface, 7-node execution pipeline, Memory Inspector, Score Simulator, Session management

### Phase 2 — Developer Dashboard
- Stats cards, User list with search, Per-user detail (memories, chats, traces)
- API Key management (create, list, revoke)
- V1 Integration endpoints (memories, chat, user data)

### Phase 3 — Memory Hook (CLI + MCP)
- Downloadable Python CLI tool (memory_hook.py)
- MCP server for Claude Code (memory_get_context, memory_store, memory_recall, memory_process_turn)
- Hook API endpoints: POST /api/v1/hook/context, POST /api/v1/hook/process, GET /api/v1/hook/install
- Integration Docs page at /docs with tabbed guides (Claude Code, Emergent, CLI, REST API)
- System prompt injection: memories formatted as context prefix

## Backlog
- P1: Real Pinecone integration, Redis persistence, rate limiting
- P2: User metadata, memory export/import, webhook notifications
