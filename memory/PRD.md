# Remember — AI Memory System PRD

## Architecture
- Frontend: React + React Flow + Shadcn UI + Tailwind + Recharts
- Backend: FastAPI with JWT + Google OAuth, V1 API, agents, evaluation
- Database: MongoDB + Redis (supervisor-managed)
- AI: OpenAI GPT-4o-mini via Emergent LLM key
- Design: Pure black bg (#000), yellow-400 accents, IBM Plex Sans + JetBrains Mono

## Implemented
- JWT + Google OAuth auth, password reset flow
- Welcome landing page (public), Login/Signup with both auth methods
- Dashboard (5 tabs): Users, API Keys, Connect DB, Evaluation, Agents
- Agent categories: Sales, Customer Chatbot, Education, Research, General, Custom
- Category-specific scoring weights (e.g., sales=high recency, research=high relevance)
- Per-agent detail: memory count, user count, avg score, active memories, scoring weights
- Agent-scoped memory isolation (agent_id tagging)
- Playground: Chat + execution pipeline + memory inspector + score simulator
- Scoring fix: LLM relevance + final_score persisted to Redis after scoring
- Score bars: Red/Yellow/Green color coding based on value
- MCP server + CLI + REST API + hook endpoints
- LoCoMo benchmark + history chart + database configs
