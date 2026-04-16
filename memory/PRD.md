# AI Memory System - PRD

## Original Problem Statement
Build a full-stack AI memory system with visual execution tracing, similar to n8n, designed for developers to understand how AI memory works in real time. Later expanded with developer dashboard for multi-user agent integration.

## Architecture
- **Frontend**: React + React Flow + Shadcn UI + Tailwind CSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB (chat history, executions, sessions, users, api_keys) + Redis (memory metadata)
- **AI**: OpenAI GPT-4o-mini via Emergent LLM key
- **Vector Store**: Simulated Pinecone (keyword similarity)

## What's Been Implemented

### Phase 1 — Core Platform
- [x] Chat Interface with optimistic updates, session management
- [x] 7-node execution pipeline visualization (React Flow)
- [x] Memory Inspector with score bars, thumbs up/down feedback
- [x] Live Score Simulator with sliders and threshold (0.42)
- [x] Session management (create, switch, delete, auto-name)

### Phase 2 — Developer Dashboard + API Integration
- [x] Navigation sidebar (Chat ↔ Dashboard)
- [x] Developer Dashboard at /dashboard with:
  - Stats cards (Users, Memories, Chats, Executions, API Keys, API Calls, Sessions)
  - User list with search/filter
  - Per-user detail: memory timeline, chat history, execution traces
- [x] API Key management (create, list, revoke)
- [x] V1 Integration endpoints (API key protected):
  - POST /api/v1/memories — store memories for any user
  - POST /api/v1/chat — chat with full pipeline for any user
  - GET /api/v1/users/{user_id}/memories — get user memories
- [x] Integration code snippets in dashboard
- [x] Flexible user identification (any string ID)

## Prioritized Backlog
### P1
- Real Pinecone integration for production vector search
- WebSocket/SSE for real-time pipeline animation
- Redis persistence (RDB/AOF)

### P2
- User metadata (name, email, tags)
- Memory export/import
- Usage analytics and rate limiting
- Webhook notifications for memory events
