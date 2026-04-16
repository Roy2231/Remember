# MemoryLayer - PRD

## Architecture
- Frontend: React + React Flow + Shadcn UI + Tailwind + Recharts
- Backend: FastAPI with JWT auth, Google OAuth, V1 API, agents, evaluation
- Database: MongoDB + Redis
- AI: OpenAI GPT-4o-mini via Emergent LLM key

## Pages: / (Welcome), /login, /signup, /forgot-password, /reset-password, /dashboard, /playground, /docs

## Implemented
- JWT + Google OAuth (Emergent-managed) authentication
- Password reset flow (token-based)
- Welcome landing page, Login/Signup with both auth methods
- Dashboard (5 tabs): Users, API Keys, Connect DB, Evaluation, Agents
- Agent-scoped memory isolation (memories tagged with agent_id via API key)
- Playground: Chat + execution pipeline + memory inspector + score simulator
- MCP server + CLI tool + REST API + hook endpoints
- LoCoMo benchmark suite + benchmark history chart
- Database connection configs (PostgreSQL, MySQL, MongoDB, Pinecone, Weaviate, ChromaDB)
