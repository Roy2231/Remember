# Remember - A persistent memory layer for AI agents

[![CI](https://github.com/Roy2231/remember/actions/workflows/ci.yml/badge.svg)](https://github.com/Roy2231/remember/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Open source, and it shows its work.**

Remember stores what your agent learns about each person, decides which
memories are worth recalling for each message, and gives you a trace of every
decision it made. You bring the language model, the data and the tools.

## How it works

Every chat turn runs through the same pipeline:

```
retrieve → score → filter → respond → extract → store
```

1. **Retrieve** candidate memories for the person who is talking.
2. **Score** each one for relevance to the message, using your LLM.
3. **Filter** out anything below the threshold.
4. **Respond** with the surviving memories as context.
5. **Extract** new facts from the exchange.
6. **Store** them for next time.

A memory's final score combines four signals: relevance, recency, how often it
has been used, and feedback from people. The weights are set per agent, so a
sales assistant can favour recent context while a research assistant favours
relevance.

## Features

| | |
| --- | --- |
| **Playground** | Chat, then inspect, rate, switch off or delete memories, and read a step-by-step trace of each turn. |
| **Dashboard** | Manage agents, API keys and end users. Tune score weights against your real memories. |
| **Evaluation** | Latency figures from live traffic and a small LoCoMo-style benchmark. |
| **HTTP API** | Store memories and run memory-augmented chat from your own app. |
| **Coding tools** | A Claude Code plugin, an MCP server for other tools, and a plain CLI. |

## Make it yours

| | |
| --- | --- |
| **Any LLM** | OpenAI, Anthropic, Gemini, local models through Ollama, or any OpenAI-compatible server. Chosen with environment variables. [Guide](docs/extending.md#llm-providers) |
| **Your data** | Import CSV, JSON, JSONL, text or Markdown as memories with one command, or write a connector for your own source. [Guide](docs/extending.md#data-connectors) |
| **Your tools** | Claude Code, Cursor, Windsurf, Cline and anything else that speaks MCP or can run a command. [Guide](docs/coding-tools.md) |
| **Plugins** | Add providers and connectors from your own Python package. No fork needed. [Guide](docs/extending.md#packaging-a-plugin) |

Nothing here calls home. There is no hosted service, no telemetry and no
third-party script. Your accounts, keys and memories live in your own database.

## Try it in two minutes

You need Python and Node, and nothing else. No database, no Redis, no API key.
Everything runs in memory with a canned stand-in LLM and is gone when you stop it.

```bash
pip install -r backend/requirements-dev.txt
python backend/demo.py                      # API on :8001

cd frontend && npm install && npm run dev   # site on http://localhost:3000
```

Sign in with `demo@example.com` and `demo-password`.

To use a real model in the demo, set `OPENAI_API_KEY` (or any other provider
listed below) before starting `demo.py`.

## Run it for real

### Backend

Requires Python 3.11 or newer and Redis. Accounts, agents, keys and traces are
kept in a SQLite file, which needs no setup.

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env        # then fill it in
uvicorn server:app --port 8001
```

**Required settings**

| Variable | Purpose |
| --- | --- |
| `JWT_SECRET` | Long random string used to sign login tokens |

**Language model (set at least one)**

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | Hosted model APIs |
| `OLLAMA_MODELS`, `OLLAMA_BASE_URL` | Local models through Ollama |
| `LLM_BASE_URL`, `LLM_MODELS`, `LLM_API_KEY` | Any other OpenAI-compatible server |
| `REMEMBER_DEFAULT_MODEL`, `REMEMBER_EXTRACTOR_MODEL` | Model to use when an agent does not choose one, for example `ollama:llama3.2` |

**Optional settings**

| Variable | Purpose |
| --- | --- |
| `DATABASE_PATH` | SQLite file to use. Defaults to `backend/remember.db`, created on first run |
| `REDIS_URL` | Defaults to `redis://localhost:6379/0` |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Creates an admin account at startup. Skipped if no password is set |
| `CORS_ORIGINS` | Comma-separated allowed origins. Defaults to `*` |
| `ACCESS_TOKEN_MINUTES` | How long a login lasts. Defaults to 720 |
| `REMEMBER_PLUGINS` | Comma-separated Python modules to load at startup |
| `DEV_RETURN_RESET_TOKEN` | Local development only. See [Password reset](#password-reset) |

If Redis is unreachable the app keeps serving: reads return empty and writes
answer `503`.

### Frontend

Requires Node 18 or newer.

```bash
cd frontend
npm install
npm run dev          # development, proxies /api to http://localhost:8001
npm run build        # production files in frontend/build
```

If the built site is served from a different origin than the API, set
`VITE_BACKEND_URL` (see `frontend/.env.example`) and add the site's origin to
`CORS_ORIGINS`.

## Use the API

Create an API key in the dashboard, or create an agent, which comes with its own
key.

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
| `POST /api/v1/chat` | Chat with memory. Extracts and stores new memories |
| `GET /api/v1/users/{user_id}/memories` | List a user's memories |
| `POST /api/v1/hook/context` | Get a ready-made memory context block for a message |
| `POST /api/v1/hook/process` | Extract and store memories from a finished turn |
| `GET /api/v1/hook/install` | Download `memory_hook.py` |

The last three let you keep your own model and chat loop: ask for context before
you call your model, then report the finished turn afterwards.

## Who can see what

- An API request only reads, scores, ages and reuses memories that belong to the
  `user_id` in that request.
- An agent's key only sees memories stored through that agent, and uses that
  agent's model and score weights.
- Playground memories and API-user memories are separate pools.
- Every dashboard and playground endpoint requires a signed-in user.

## Password reset

`POST /api/auth/forgot-password` creates a reset token but does not return it,
because returning it would let anyone reset any account. Email delivery is not
wired up yet. To add it, send the token from `forgot_password` in
`backend/server.py` using your own mail provider.

For local development, set `DEV_RETURN_RESET_TOKEN=true` to get the token back in
the response.

## Project layout

```
backend/
  server.py              FastAPI routes and the shared memory pipeline
  memory_system.py       Redis memory store, scoring, prompts
  llm/                   Pluggable LLM providers
  connectors/            Data-source connectors and the import CLI
  plugins.py             Loads third-party plugins
  auth.py                Email and password sign-in (JWT)
  store.py               SQLite document store for accounts, agents, keys and traces
  demo.py                Runs everything in memory, no services needed
  benchmark_cases.py     Benchmark fixtures
  static/memory_hook.py  Downloadable CLI and MCP server
  tests/                 pytest suite, needs no external services
frontend/                React, Vite and Tailwind
integrations/
  claude-code/           Claude Code plugin (MCP server and hooks)
docs/                    Extending and integration guides
```

## Tests

```bash
pip install -r backend/requirements-dev.txt
pytest backend/tests
```

The suite runs the real app against an in-memory database and Redis with a scripted
LLM, so it needs no services and no API key.

## Known limits

- Retrieval is keyword overlap, standing in for a real vector search.
- Playground sessions, memories and the API-key list are shared between all
  signed-in dashboard users instead of being scoped per account.
- Sign-in is email and password only. There is no social login.
- The memory store is Redis only. It is not yet pluggable.

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and
please report security problems privately as described in
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
