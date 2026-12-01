# Remember — AI Memory System

[![CI](https://github.com/Roy2231/remember/actions/workflows/ci.yml/badge.svg)](https://github.com/Roy2231/remember/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An open-source memory layer for AI agents, with a developer dashboard for seeing
exactly what it does. Bring your own LLM, your own data and your own tools. Every chat turn runs through a traced pipeline:

```
retrieve candidates → LLM relevance score → threshold filter → respond → extract new memories → store
```

Each memory's final score blends four signals — relevance, recency, frequency of
use, and user feedback — with weights that depend on the agent's category.

## What's in the box

| Area | What it does |
| --- | --- |
| **Playground** | Chat, inspect/toggle/delete memories, and read a step-by-step trace of every turn |
| **Dashboard** | End users, API keys, agents, score tuning |
| **Evaluation** | Latency metrics from real traces plus a small LoCoMo-style benchmark |
| **V1 API** | `X-API-Key` endpoints for storing memories and memory-augmented chat |
| **Hook** | `memory_hook.py`, a CLI + MCP server + Claude Code plugin that adds memory to coding tools |

## Make it yours

| | |
| --- | --- |
| **Any LLM** | OpenAI, Anthropic, Gemini, local models through Ollama, or any OpenAI-compatible server — chosen with environment variables. [Guide](docs/extending.md#llm-providers) |
| **Your data** | Import CSV, JSON, JSONL, text or Markdown as memories with one command, or write a connector for your own source. [Guide](docs/extending.md#data-connectors) |
| **Your tools** | Claude Code plugin, MCP server for Cursor / Windsurf / Cline / others, plain CLI and HTTP API. [Guide](docs/coding-tools.md) |
| **Plugins** | Add providers and connectors from your own Python package, no fork needed. [Guide](docs/extending.md#packaging-a-plugin) |

## Layout

```
backend/
  server.py            FastAPI routes + the shared memory pipeline
  memory_system.py     Redis memory store, scoring, prompts
  llm/                 Pluggable LLM providers
  connectors/          Data-source connectors + import CLI
  plugins.py           Loads third-party plugins
  auth.py              Email + password sign-in (JWT)
  demo.py              Runs everything in memory, no services needed
  benchmark_cases.py   Benchmark fixtures
  static/memory_hook.py  Downloadable CLI / MCP server
  tests/               pytest suite (no external services needed)
frontend/              React + Vite + Tailwind
integrations/
  claude-code/         Claude Code plugin (MCP server + hooks)
docs/                  Extending and integration guides
```

## Try it in two minutes

No database, no Redis and no API key needed — everything runs in memory with a
canned stand-in LLM, and is gone when you stop it.

```bash
pip install -r backend/requirements-dev.txt
python backend/demo.py                      # API on :8001

cd frontend && npm install && npm run dev   # site on http://localhost:3000
```

Sign in with `demo@example.com` / `demo-password`. Set `OPENAI_API_KEY` (or any
other provider below) before starting `demo.py` to use a real model.

## Running it for real

**Backend** (Python 3.11+, MongoDB, Redis):

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env        # then fill it in
uvicorn server:app --port 8001
```

Settings in `backend/.env`:

| Variable | Required | Purpose |
| --- | --- | --- |
| `MONGO_URL` | yes | MongoDB connection string |
| `DB_NAME` | yes | Database name |
| `JWT_SECRET` | yes | Long random string used to sign login tokens |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | one LLM | Hosted model APIs |
| `OLLAMA_MODELS`, `OLLAMA_BASE_URL` | one LLM | Local models through Ollama |
| `LLM_BASE_URL`, `LLM_MODELS`, `LLM_API_KEY` | one LLM | Any other OpenAI-compatible server |
| `REMEMBER_DEFAULT_MODEL`, `REMEMBER_EXTRACTOR_MODEL` | no | Model used when an agent does not choose one, e.g. `ollama:llama3.2` |
| `REMEMBER_PLUGINS` | no | Comma-separated Python modules to load at startup |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | no | Seeds an admin account at startup. Skipped if no password is set |
| `REDIS_URL` | no | Defaults to `redis://localhost:6379/0` |
| `CORS_ORIGINS` | no | Comma-separated allowed origins. Defaults to `*` |
| `ACCESS_TOKEN_MINUTES` | no | Login lifetime. Defaults to 720 |
| `DEV_RETURN_RESET_TOKEN` | no | Local development only — see below |

At least one LLM must be configured; [docs/extending.md](docs/extending.md) has
the details.

If Redis is unreachable the app keeps serving: reads return empty and writes
answer `503`.

**Frontend** (Node 18+):

```bash
cd frontend
npm install
npm run dev          # development, proxies /api to http://localhost:8001
npm run build        # production files in frontend/build
```

For a production build served from a different origin than the API, set
`VITE_BACKEND_URL` (see `frontend/.env.example`) and add that site's origin to
`CORS_ORIGINS`.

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
- Sign-in is email + password only; there is no social login.
- The memory store is Redis only; it is not yet pluggable.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Please report
security problems privately as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
