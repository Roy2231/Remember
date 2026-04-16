# AI Memory System - PRD

## Architecture
- Frontend: React + React Flow + Shadcn UI + Tailwind (4 pages: Playground, Dashboard, Docs)
- Backend: FastAPI with V1 API, evaluation endpoints, benchmark runner
- Database: MongoDB + Redis (supervisor-managed)
- AI: OpenAI GPT-4o-mini via Emergent LLM key
- Integration: MCP server + CLI tool + REST API

## Implemented Features

### Playground (/)
- Chat with AI that builds/uses memories in real-time
- 7-node execution pipeline visualization (React Flow)
- Memory Inspector with scores, feedback (thumbs up/down), toggle, search
- Live Score Simulator with weighted sliders + threshold 0.42
- Session management (create, switch, delete, auto-name)

### Developer Dashboard (/dashboard)
- Stats cards (Users, Memories, Chats, Executions, API Keys, API Calls, Sessions)
- **Users tab**: Searchable user list, per-user detail (memory timeline, chat history, execution traces)
- **API Keys tab**: Create/list/revoke keys, integration code snippets
- **Connect DB tab**: Config for PostgreSQL, MySQL, MongoDB, Pinecone, Weaviate, ChromaDB
- **Evaluation tab**: Live latency metrics (per-node avg/p50/p95), memory hit rate, filter ratio; LoCoMo benchmark runner (QA, retrieval quality, multi-hop, consistency)

### Integration Docs (/docs)
- Quick Start guide, tabbed Setup Guide (Claude Code MCP, Emergent, CLI, REST API)
- Downloadable memory_hook.py (CLI + MCP server)

### V1 API (API key protected)
- POST /api/v1/memories, POST /api/v1/chat, GET /api/v1/users/{user_id}/memories
- POST /api/v1/hook/context, POST /api/v1/hook/process, GET /api/v1/hook/install
