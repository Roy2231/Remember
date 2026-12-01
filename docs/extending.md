# Extending Remember

Remember has three extension points. None of them needs a fork.

| You want to… | Use |
| --- | --- |
| Run on a different LLM | [LLM providers](#llm-providers) |
| Load your own data as memories | [Data connectors](#data-connectors) |
| Give a coding tool or agent memory | [coding-tools.md](coding-tools.md) |

## LLM providers

Every model call in the app goes through `llm.complete(...)` in `backend/llm/`.
Which service answers is configuration.

### Built-in providers

| Provider | Turn it on with | Notes |
| --- | --- | --- |
| `openai` | `OPENAI_API_KEY` | `OPENAI_BASE_URL` to use a proxy |
| `anthropic` | `ANTHROPIC_API_KEY` | |
| `gemini` | `GEMINI_API_KEY` | |
| `ollama` | `OLLAMA_MODELS=llama3.2,qwen2.5` | `OLLAMA_BASE_URL` defaults to `http://localhost:11434/v1` |
| `custom` | `LLM_BASE_URL` + `LLM_MODELS` (+ `LLM_API_KEY`) | Any OpenAI-compatible server: Groq, OpenRouter, vLLM, LM Studio, Together, … |
| `emergent` | `EMERGENT_LLM_KEY` + the `emergentintegrations` package | Only used for a vendor whose own key is not set |

Configure as many as you like. The dashboard's model picker (`GET /api/models`)
lists whatever is usable.

### Model ids

- Catalog names such as `gpt-4o-mini` or `claude-sonnet-4.5` (see `CATALOG` in
  `backend/llm/__init__.py`).
- Or the explicit form `<provider>:<model>` — `ollama:llama3.2`,
  `custom:llama-3.3-70b-versatile`, `openai:gpt-4.1`. This works for any model
  the provider serves, listed or not.

`REMEMBER_DEFAULT_MODEL` sets the model used when nothing else is specified
(chat and relevance scoring). `REMEMBER_EXTRACTOR_MODEL` sets the one used for
memory extraction. Each agent can override the model in the dashboard.

Fully local example:

```bash
ollama pull llama3.2
export OLLAMA_MODELS=llama3.2
export REMEMBER_DEFAULT_MODEL=ollama:llama3.2
```

### Writing a provider

```python
# my_remember_plugin.py
import llm

class MyProvider(llm.LLMProvider):
    name = "mine"

    def is_configured(self):
        return True                      # e.g. check an env var

    def models(self):                    # shown in the dashboard as "mine:fast"
        return [{"model": "fast", "label": "My Fast Model"}]

    async def complete(self, *, model, system, prompt, purpose="chat"):
        # purpose is "chat", "scorer" or "extractor"
        return await call_my_model(model, system, prompt)   # must return a string

llm.register_provider(MyProvider())
```

Load it by putting the module on `PYTHONPATH` and setting
`REMEMBER_PLUGINS=my_remember_plugin`. Registering a provider under an existing
name (say `openai`) replaces the built-in one.

What the pipeline expects from a model: the scorer must answer with JSON like
`{"score": 0.75, "reason": "..."}` and the extractor with a JSON array of
strings. Replies wrapped in code fences or prose are tolerated; small local
models that ignore the format will simply score everything as neutral and
extract nothing.

## Data connectors

A connector turns a data source into text snippets, one per memory. The import
CLI sends them to a running server through the V1 API:

```bash
cd backend
export MEMORY_API_URL=http://localhost:8001
export MEMORY_API_KEY=mk_live_...

python -m connectors csv customers.csv --column notes --user-id user_42
python -m connectors jsonl events.jsonl --field summary --user-id user_42
python -m connectors text handbook.md --paragraphs --user-id team
python -m connectors csv crm.csv --column name --column plan --user-id acct_7   # "name: Ada; plan: pro"
python -m connectors json facts.json --user-id me --dry-run                     # preview only
```

Built in: `text` (also Markdown), `csv`, `jsonl`, `json`. Exact duplicates for
the same user are skipped by the server, so re-running an import is safe.
Memories are stored as written — one row, one memory — so pick the column that
holds a self-contained fact.

### Writing a connector

```python
# my_remember_plugin.py
import connectors

def load_postgres(location, fields=None, **options):
    """Postgres: one memory per row of the given query."""
    import psycopg
    with psycopg.connect(location) as conn:
        for (text,) in conn.execute("SELECT note FROM customer_notes"):
            yield text

connectors.register_source("postgres", load_postgres)
```

```bash
REMEMBER_PLUGINS=my_remember_plugin python -m connectors postgres "postgresql://..." --user-id user_42
```

`location` is whatever your connector needs (a path, URL or connection string).

## Packaging a plugin

For something you want others to `pip install`, declare an entry point and it
loads automatically, with no `REMEMBER_PLUGINS` needed:

```toml
# pyproject.toml of your package
[project.entry-points."remember.plugins"]
my_plugin = "my_package.remember_plugin"
```

A plugin that fails to import is logged and skipped; it never stops the server.
Plugins run with the server's full privileges, so install only ones you trust.
