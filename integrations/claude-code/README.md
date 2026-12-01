# Remember — Claude Code plugin

Gives Claude Code a long-term memory stored on your own Remember server.

- **Before each prompt** the plugin looks up memories relevant to what you typed
  and adds them to Claude's context.
- **When a turn ends** it sends your prompt and Claude's reply to the server,
  which extracts and stores anything worth remembering.
- Claude also gets four tools (`memory_get_context`, `memory_store`,
  `memory_recall`, `memory_process_turn`) for explicit use.

## Install

1. Run a Remember server and create an API key in its dashboard.
2. Export the settings in the shell you start Claude Code from:

   ```bash
   export MEMORY_API_URL=https://your-remember-server.example.com
   export MEMORY_API_KEY=mk_live_...
   export MEMORY_USER_ID=my_project      # memories are kept per user id
   ```

3. In Claude Code:

   ```
   /plugin marketplace add Roy2231/remember
   /plugin install remember@remember
   ```

Needs `python3` on your PATH; nothing else to install.

## Good to know

- Your prompts and Claude's replies are sent to the server at `MEMORY_API_URL`,
  and from there to whichever LLM that server is configured with. Point it only
  at a server you trust.
- If the variables are unset or the server is unreachable, the hooks do nothing
  and never block your session. Set `MEMORY_HOOK_DEBUG=1` to see why on stderr.
- `memory_hook.py` here is a copy of `backend/static/memory_hook.py`; edit that
  one and copy it over (a test checks they match).
