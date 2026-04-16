# AI Memory System (MemoryLayer) - PRD

## Architecture
- Frontend: React + React Flow + Shadcn UI + Tailwind + Recharts
- Backend: FastAPI with JWT auth, V1 API, evaluation, agents
- Database: MongoDB + Redis (supervisor-managed)
- AI: OpenAI GPT-4o-mini via Emergent LLM key

## Pages & Routes
- / → Welcome (public marketing page)
- /login → Login, /signup → Signup
- /dashboard → Developer Dashboard (protected)
- /playground → Memory Playground (protected)
- /docs → Integration Docs (protected)

## Implemented Features
### Auth: JWT login/signup, Bearer tokens, admin seeding
### Welcome: Marketing landing page with hero, features, CTA
### Dashboard (5 tabs): Users, API Keys, Connect DB, Evaluation, Agents
### Playground: Chat + execution pipeline + memory inspector + score simulator
### Integration: MCP server + CLI tool + REST API + hook endpoints
### Scoring Fix: LLM relevance persisted to Redis after scoring
### Benchmark: LoCoMo suite (6 tests), history chart with recharts
### Agents: CRUD with isolated API keys per agent
