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
third-party script. Everything is stored in one file on the machine that runs
it. Sign-in is optional and uses your own GitHub OAuth app.

## Try it in two minutes

You need Python and Node, and nothing else. No database server and no API key.
Everything runs in memory with a canned stand-in LLM and is gone when you stop it.

```bash
pip install -r backend/requirements-dev.txt
python backend/demo.py                      # API on :8001

cd frontend && npm install && npm run dev   # site on http://localhost:3000
```

To use a real model in the demo, set `OPENAI_API_KEY` (or any other provider
listed below) before starting `demo.py`.

## Run it for real

### Backend

Requires Python 3.11 or newer, and nothing else. There is no database server
to install.

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env        # then choose a model
uvicorn server:app --port 8001
```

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
| `DATABASE_PATH` | The file that holds all data. Defaults to `backend/remember.db`, created on first run |
| `CORS_ORIGINS` | Comma-separated allowed origins. Defaults to `*` |
| `REMEMBER_PLUGINS` | Comma-separated Python modules to load at startup |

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

### One server, or Docker

After `npm run build`, the backend serves the site too, so a single process on
one port is the whole product: open `http://localhost:8001`.

The same thing as a container:

```bash
docker build -t remember .
docker run -p 8001:8001 -v remember-data:/data -e OPENAI_API_KEY=... remember
```

### Deploy on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Roy2231/remember)

The button reads `render.yaml` and creates one web service from the
`Dockerfile`. Use your own fork's address in the link to deploy your fork.

1. **Switch on sign-in.** A Render address is public. Render asks for
   `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` and `GITHUB_ALLOWED_USERS` while
   creating the service (see [Sign-in](#sign-in)). The callback URL for your
   GitHub OAuth app is `https://<your-service>.onrender.com/api/auth/github/callback`.
   If you leave all three empty, there is no sign-in and anyone on the internet
   shares one open workspace. Leave only `GITHUB_ALLOWED_USERS` empty to let
   anyone with a GitHub account sign up for a private workspace (see
   [Running it for many people](#running-it-for-many-people)).
2. **Add a language model key.** The blueprint is set up for Gemma 26B, an open
   model, through [OpenRouter](https://openrouter.ai): paste your OpenRouter key
   as `LLM_API_KEY` while creating the service. To use another model, change the
   `LLM_` values in the service's **Environment** tab, or remove them and set
   `OPENAI_API_KEY` or another provider key instead. Every account shares this
   key, up to `SHARED_MODEL_DAILY_LIMIT` requests a day each (5 in the
   blueprint), and can add a key of its own to go past that.
3. **Decide about storage.** Render's free plan has no permanent disk, so all
   data is erased whenever the service restarts or goes to sleep. To keep data,
   switch to a paid plan and enable the `disk` lines in `render.yaml`.

## Use the API

Without sign-in no key is needed. With [sign-in](#sign-in) switched on, create an
API key in the dashboard and add `-H "X-API-Key: $KEY"` to each call. To keep one
app's memories in their own space, create an agent and use its key.

```bash
# Store facts about one of your end users
curl -X POST $URL/api/v1/memories -H "Content-Type: application/json" \
  -d '{"user_id": "user_42", "memories": ["Prefers TypeScript"]}'

# Chat with memory
curl -X POST $URL/api/v1/chat -H "Content-Type: application/json" \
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

## Where your data lives

Everything Remember stores (memories, agents, API keys, chat history and
traces) is in a single SQLite file on the machine that runs it:
`backend/remember.db`, or wherever `DATABASE_PATH` points. Nothing is sent to
the authors of Remember or to any hosted service, and the server listens only on
your own machine (`127.0.0.1`) unless you start it with another `--host`.

- **Back up or move** your data by copying that file while the server is stopped.
- **Erase** everything by deleting it.

One thing does leave the machine: the text sent to your language model. With a
hosted model (OpenAI, Anthropic, Gemini), each message and the memories being
scored go to that provider. To keep everything on your device, use a local
model through [Ollama](docs/extending.md#llm-providers).

## Sign-in

Out of the box Remember has no sign-in: anyone who can reach the server can open
the dashboard and read, change or delete everything in it. That suits your own
machine or a private network.

To protect a server, switch on sign-in with GitHub. You use your own GitHub
OAuth app, so nothing depends on anyone else:

1. On GitHub open **Settings → Developer settings → OAuth Apps → New OAuth App**.
2. Set **Authorization callback URL** to your site's address followed by
   `/api/auth/github/callback`, for example
   `http://localhost:3000/api/auth/github/callback` in development.
3. Put the app's client ID and a generated client secret in `backend/.env`:

| Variable | Purpose |
| --- | --- |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | From your OAuth app. Setting both switches sign-in on |
| `GITHUB_ALLOWED_USERS` | Comma-separated GitHub usernames that may sign in. **If empty, anyone with a GitHub account can** |
| `FRONTEND_URL` | Only when the site and the API are on different addresses: where to send people after sign-in |
| `SESSION_DAYS` | How long a sign-in lasts. Defaults to 30 |

With sign-in on, the dashboard and playground need a signed-in user and the HTTP
API needs an API key. Remember reads only the person's public GitHub profile. It
asks for no access to repositories or email and does not keep GitHub's token.

### Running it for many people

With sign-in on, every GitHub account gets its own private workspace: its own
agents, API keys, end users, sessions, traces and memories. An account cannot
list, read, change or delete anything in another account's workspace, and an API
key only reaches the workspace it was created in. Leave `GITHUB_ALLOWED_USERS`
empty to let anyone with a GitHub account sign up.

Each account can also bring its own language model key on the **Model key**
page (OpenRouter, OpenAI, Anthropic, Groq or Google AI Studio). That key is used for that
account's requests only.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | A long random value. Needed for accounts to save their own model key: keys are encrypted with it before they are stored. If you change it, saved keys stop working and have to be entered again |
| `SHARED_MODEL_DAILY_LIMIT` | How many model-using requests a day each account may make on the server's own model key. `0` or unset means no limit. Accounts using their own key are never limited |

A server with sign-in also protects itself from heavy use. Each limit can be
changed, and `0` switches it off:

| Variable | Default with sign-in | Purpose |
| --- | --- | --- |
| `RATE_LIMIT_PER_MINUTE` | 300 | Requests a minute for one account, dashboard and API together |
| `MAX_MEMORIES_PER_WORKSPACE` | 20000 | Memories one account can store |
| `MAX_AGENTS_PER_WORKSPACE` | 50 | Agents one account can create |
| `MAX_API_KEYS_PER_WORKSPACE` | 100 | Active API keys one account can hold |

Anyone can erase their own workspace under **Model & account → Delete my data**.

The site has Terms and Privacy pages at `/terms` and `/privacy`, written for
the service at remembermemory.live. If you open your own server to the public,
edit `frontend/src/pages/Legal.jsx` and `frontend/src/lib/site.js` so they
describe your service and name your contact address.

If the server has no model key of its own, accounts must add theirs before the
playground and the chat API work. Storing memories and reading them back needs
no model.

Data created while sign-in was off belongs to the single local workspace and is
not shown to signed-in accounts.

## Who can see what

- With sign-in on, each account only sees its own workspace. Everything below
  applies inside one workspace.
- An API request only reads, scores, ages and reuses memories that belong to the
  `user_id` in that request.
- An agent's key only sees memories stored through that agent, and uses that
  agent's model and score weights.
- Playground memories and API-user memories are separate pools.

## Project layout

```
backend/
  server.py              FastAPI routes and the shared memory pipeline
  memory_system.py       The memory pipeline: retrieval, scoring, prompts
  memory_store.py        Where memories are kept (local SQLite file)
  llm/                   Pluggable LLM providers
  connectors/            Data-source connectors and the import CLI
  plugins.py             Loads third-party plugins
  auth.py                Optional sign-in with GitHub
  workspace.py           Keeps each account's data apart
  personal_model.py      An account's own model key
  security.py            Security headers, request size cap and rate limits
  store.py               Local SQLite store for agents, keys and traces
  demo.py                Runs everything in memory, no services needed
  benchmark_cases.py     Benchmark fixtures
  static/memory_hook.py  Downloadable CLI and MCP server
  tests/                 pytest suite, needs no external services
frontend/                React, Vite and Tailwind
Dockerfile               One image with the API and the built site
render.yaml              Render blueprint
integrations/
  claude-code/           Claude Code plugin (MCP server and hooks)
docs/                    Extending and integration guides
```

## Tests

```bash
pip install -r backend/requirements-dev.txt
pytest backend/tests
```

The suite runs the real app against an in-memory database with a scripted
LLM, so it needs no services and no API key.

## Known limits

- Signed-in users share one workspace: agents, keys and playground sessions are
  not separated per person.
- Retrieval is keyword overlap, standing in for a real vector search.
- One server process at a time. The local file store is not meant to be shared
  between several machines.

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and
please report security problems privately as described in
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
