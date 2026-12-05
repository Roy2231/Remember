# Contributing to Remember

Thanks for wanting to help. Bug reports, fixes, docs, new LLM providers, new
data connectors and integrations for other tools are all welcome.

## Getting set up

```bash
git clone https://github.com/Roy2231/remember && cd remember
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements-dev.txt
pytest backend/tests
```

The tests use an in-memory database and Redis and a scripted LLM, so they need no
services and no API keys.

To see your change in the app without installing anything else:

```bash
python backend/demo.py                      # in-memory backend with a canned LLM
cd frontend && npm install && npm run dev   # http://localhost:3000, demo@example.com / demo-password
```

## Making a change

1. For anything larger than a small fix, open an issue first so we can agree on
   the approach before you spend time on it.
2. Branch from `main`.
3. Add or update tests. A bug fix should come with a test that fails without it.
4. Run `pytest backend/tests`, and `npm run build` in `frontend/` if you touched it. CI runs both
   on every pull request.
5. Open a pull request that says what changed and why.

## Where things go

| Adding… | Put it in | Guide |
| --- | --- | --- |
| An LLM provider | `backend/llm/` | [docs/extending.md](docs/extending.md#llm-providers) |
| A data connector | `backend/connectors/` | [docs/extending.md](docs/extending.md#data-connectors) |
| A coding-tool integration | `integrations/<tool>/` | [docs/coding-tools.md](docs/coding-tools.md) |
| An API endpoint | `backend/server.py` | |
| A dashboard page | `frontend/src/pages/` | [frontend/README.md](frontend/README.md) |

Providers and connectors that need a third-party package are usually better
published as a separate plugin package than added here, so the core stays light.

## Ground rules

- **Keep users isolated.** A V1 request may only read or change memories that
  belong to the `user_id` in that request. New code paths need a test proving it.
- **No secrets** in code, tests, fixtures or logs.
- **New dependencies** need a reason; the built-in providers use plain HTTP on
  purpose.
- `backend/static/memory_hook.py` must stay standard-library only. After editing
  it, copy it to `integrations/claude-code/memory_hook.py`.
- Match the style of the code around you.

## Security issues

Please do not open a public issue for a vulnerability. See [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your work is released under the
[MIT License](LICENSE).
