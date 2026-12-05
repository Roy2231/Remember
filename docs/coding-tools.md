# Memory for AI coding tools

`memory_hook.py` connects coding tools to a Remember server. It is one Python
file with no dependencies, and works three ways: as an MCP server, as Claude
Code hooks, and as a plain CLI.

Every setup needs the same three settings:

| Variable | Meaning |
| --- | --- |
| `MEMORY_API_URL` | Your Remember server, e.g. `http://localhost:8001` |
| `MEMORY_API_KEY` | An API key (or agent key) from the dashboard |
| `MEMORY_USER_ID` | Whose memories to use. One per person or per project |

Get the script from this repo (`backend/static/memory_hook.py`) or from a
running server: `curl -O $MEMORY_API_URL/api/v1/hook/install`.

Prompts and replies are sent to that server and on to the LLM it is configured
with, so connect only to a server you trust.

## Claude Code (automatic, through the plugin)

```
/plugin marketplace add Roy2231/remember
/plugin install remember@remember
```

with the three variables exported in your shell. Memories are injected before
each prompt and captured after each turn, with no action needed from the model.
Details: [integrations/claude-code](../integrations/claude-code/README.md).

## Any MCP-capable tool

Cursor, Windsurf, Cline, Claude Desktop, Codex CLI, Gemini CLI, VS Code and
others can run the script as an MCP server. Most take this JSON; where it goes
differs per tool (check the tool's MCP documentation):

```json
{
  "mcpServers": {
    "remember": {
      "command": "python3",
      "args": ["/absolute/path/to/memory_hook.py", "serve"],
      "env": {
        "MEMORY_API_URL": "http://localhost:8001",
        "MEMORY_API_KEY": "mk_live_...",
        "MEMORY_USER_ID": "my_project"
      }
    }
  }
}
```

Claude Code without the plugin:

```bash
claude mcp add remember -e MEMORY_API_URL=... -e MEMORY_API_KEY=... -e MEMORY_USER_ID=my_project \
  -- python3 /absolute/path/to/memory_hook.py serve
```

The server exposes `memory_get_context`, `memory_store`, `memory_recall` and
`memory_process_turn`. With MCP alone the model decides when to call them, so
add a line to the tool's rules file (`AGENTS.md`, `.cursorrules`, …):

> Before answering, call `memory_get_context` with the user's message. When you
> learn a lasting fact or preference, call `memory_store`.

## Anything else (CLI or HTTP)

```bash
python memory_hook.py context "What should I work on today?"   # prints a context block
python memory_hook.py remember "Uses pnpm, not npm"
python memory_hook.py recall
python memory_hook.py process --message "..." --response "..."
```

Or call the API directly from your own agent. See the endpoints in the
[README](../README.md#use-the-api).
