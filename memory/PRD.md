# Remember — AI Memory System (PRD)

## Problem Statement
Full-stack AI memory system (n8n-inspired) for developers: visual execution tracing, chat playground, memory inspector, score simulator, dashboard, LoCoMo benchmark, and MCP/CLI hook.

## Tech Stack
- React + @xyflow/react + Recharts + Shadcn/Tailwind (frontend)
- FastAPI + MongoDB (persistent) + Redis (ephemeral) + Emergent LLM Key (backend)
- JWT + Google OAuth (auth)

## Completed
- MVP playground (chat, memory inspector, React Flow visualizer)
- Session isolation + thumbs up/down feedback
- Developer Dashboard (users, API keys, agents, benchmarks, simulator)
- MCP/CLI Hook (downloadable memory_hook.py)
- Dark/Yellow theme redesign ("Remember")
- Evaluation benchmark (simplified LoCoMo) + history chart
- JWT + Google OAuth + password reset
- Agents with category + SOTA model selector (Claude Sonnet 4.5, GPT-4o, GPT-5.2, Gemini 3)
- Redis graceful degradation (try/except wrappers)
- CORS login fix (allow_credentials removed)
- Watermark removed
- **[Feb 2026] Performance fix: Redis health check cached (200ms socket probe + 15s/30s TTL). Dashboard endpoints 50–100× faster. Endpoints <150ms whether Redis is up or down.**

## Architecture
```
/app/backend/
  server.py               # FastAPI routes (auth, v1 API, dashboard, playground)
  memory_system.py        # Memory CRUD, LLM calls, cached Redis health
  auth.py                 # JWT
  static/memory_hook.py   # MCP/CLI downloadable

/app/frontend/src/components/
  AuthContext, AuthPages, WelcomePage
  DeveloperDashboard, AgentsManager, EvaluationDashboard, DashboardSimulator
  ConnectDatabase, ChatView, ChatPanel
  ExecutionVisualizer (React Flow), MemoryInspector
  IntegrationDocs, CustomNode
```

## Backlog (Prioritized)
- **P1** — Side-by-side score-config comparison in Simulator
- **P2** — "Clear session memories" button per session in Playground
- **P3** — Refactor `server.py` (1198 lines) into `/app/backend/routes/` modules
- **P3** — Add `/app/backend/tests/` pytest regression suite

## Critical Rules
- NEVER set `allow_credentials=True` in CORS (breaks K8s ingress + bearer auth)
- Playground sessions stay in Playground — never mixed with V1 user analytics
- All LLM calls go through Emergent LLM key via `LlmChat` wrapper
- Keep Redis-graceful-degradation wrappers (`_redis_ok()` + try/except) — do NOT remove
