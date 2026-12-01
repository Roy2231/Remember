# Remember — AI Memory System

A memory layer for AI agents, with a developer dashboard for seeing exactly what
it does. Every chat turn runs through a traced pipeline:

```
retrieve candidates → LLM relevance score → threshold filter → respond → extract new memories → store
```

Each memory's final score blends four signals — relevance, recency, frequency of
use, and user feedback — with weights that depend on the agent's category.

## What's in the box

| Area | What it does |
| --- | --- |
| **Playground** | Chat, inspect/toggle/delete memories, and watch the pipeline as a node graph |
| **Dashboard** | End users, API keys, agents, score simulator |
| **Evaluation** | Latency metrics from real traces plus a small LoCoMo-style benchmark |
| **V1 API** | `X-API-Key` endpoints for storing memories and memory-augmented chat |
| **Hook** | `memory_hook.py`, a CLI + MCP server that adds memory to tools like Claude Code |

## Layout

```
backend/
  server.py            FastAPI routes + the shared memory pipeline
  memory_system.py     Redis memory store, scoring, LLM calls
  auth.py              JWT + Google sign-in
  benchmark_cases.py   Benchmark fixtures
  static/memory_hook.py  Downloadable CLI / MCP server
  tests/               pytest suite (no external services needed)
frontend/              React + Tailwind + shadcn/ui + React Flow
```

## Running it

**Backend** (Python 3.11, MongoDB, Redis):

```bash
cd backend
pip install -r requirements.txt
uvicorn server:app --reload --port 8001
```

Create `backend/.env`:

| Variable | Required | Purpose |
| --- | --- | --- |
| `MONGO_URL` | yes | MongoDB connection string |
| `DB_NAME` | yes | Database name |
| `JWT_SECRET` | yes | Long random string used to sign login tokens |
| `EMERGENT_LLM_KEY` | yes | Key for the LLM calls |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | no | Seeds an admin account at startup. Skipped if no password is set |
| `REDIS_URL` | no | Defaults to `redis://localhost:6379/0` |
| `CORS_ORIGINS` | no | Comma-separated allowed origins. Defaults to `*` |
| `ACCESS_TOKEN_MINUTES` | no | Login lifetime. Defaults to 720 |
| `DEV_RETURN_RESET_TOKEN` | no | Local development only — see below |

If Redis is unreachable the app keeps serving: reads return empty and writes
answer `503`.

**Frontend:**

```bash
cd frontend
yarn install
REACT_APP_BACKEND_URL=http://localhost:8001 yarn start
```

## Tests

```bash
pip install -r backend/requirements-dev.txt
pytest backend/tests
```

The suite runs the real app against in-memory MongoDB and Redis with a scripted
LLM, so it needs no services and no API key.

## Using the V1 API

Create an API key (or an agent, which comes with its own key) in the dashboard.

```bash
# Store facts about one of your end users
curl -X POST $URL/api/v1/memories -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"user_id": "user_42", "memories": ["Prefers TypeScript"]}'

# Chat with memory
curl -X POST $URL/api/v1/chat -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"user_id": "user_42", "message": "What should I use for my new project?"}'
```

| Endpoint | Purpose |
| --- | --- |
| `POST /api/v1/memories` | Store memories for a user |
| `POST /api/v1/chat` | Memory-augmented chat; extracts and stores new memories |
| `GET /api/v1/users/{user_id}/memories` | List a user's memories |
| `POST /api/v1/hook/context` | Get a ready-made memory context block for a message |
| `POST /api/v1/hook/process` | Extract and store memories from a finished turn |
| `GET /api/v1/hook/install` | Download `memory_hook.py` |

## Isolation rules

- A V1 request only ever reads, scores, ages and reuses memories belonging to the
  `user_id` in that request.
- A key that belongs to an agent only sees memories stored through that agent,
  and uses that agent's model and scoring weights.
- Playground memories and API-user memories are separate pools.
- Every dashboard and playground endpoint requires a signed-in user.

## Password reset

`POST /api/auth/forgot-password` creates a reset token but **does not return it**,
because returning it would let anyone reset any account. Email delivery is not
wired up yet — add your provider in `forgot_password` in `backend/server.py`.
For local development, set `DEV_RETURN_RESET_TOKEN=true` to get the token back in
the response.

## Known limits

- Retrieval is keyword overlap, standing in for a real vector search.
- Playground sessions, memories and the API-key list are shared between all
  signed-in dashboard users rather than scoped per account.
- LLM calls go through the `emergentintegrations` package, which is not on PyPI.
  To run outside Emergent, replace `_make_chat` in `backend/memory_system.py`
  with your own LLM client.

## License

[MIT](LICENSE)
