#!/usr/bin/env python3
"""
Memory Hook — CLI & MCP Server for AI Memory Integration

Adds persistent memory to any AI coding tool or agent (Claude Code, Cursor,
Windsurf, Cline, Codex CLI, ...) by injecting relevant context and capturing
new facts. Standard library only — no dependencies to install.

Usage:
    # As MCP server (any MCP-capable tool)
    python memory_hook.py serve

    # As Claude Code hooks (read the hook payload on stdin; never block the session)
    python memory_hook.py hook-prompt     # UserPromptSubmit: inject relevant memories
    python memory_hook.py hook-stop       # Stop: extract memories from the finished turn

    # CLI commands
    python memory_hook.py context "What should I work on today?"
    python memory_hook.py remember "User prefers TypeScript"
    python memory_hook.py recall "programming preferences"
    python memory_hook.py process --message "I love Python" --response "Great choice!"

Configuration (environment variables):
    MEMORY_API_URL    — Your Memory System API URL (required)
    MEMORY_API_KEY    — Your API key from the dashboard (required)
    MEMORY_USER_ID    — Default user identifier (required)

MCP setup (the JSON shape most tools use):
    {
        "mcpServers": {
            "remember": {
                "command": "python3",
                "args": ["/path/to/memory_hook.py", "serve"],
                "env": {
                    "MEMORY_API_URL": "https://your-app.example.com",
                    "MEMORY_API_KEY": "mk_live_...",
                    "MEMORY_USER_ID": "my_project"
                }
            }
        }
    }
"""

import os
import sys
import json
import argparse
import urllib.request
import urllib.error

# ── Configuration ──────────────────────────────────────────────────

API_URL = os.environ.get("MEMORY_API_URL", "").rstrip("/")
API_KEY = os.environ.get("MEMORY_API_KEY", "")
USER_ID = os.environ.get("MEMORY_USER_ID", "default")


class ApiError(Exception):
    pass


def api_request(method, path, body=None, timeout=30):
    """Make an API request to the Memory System. Raises ApiError on failure."""
    if not API_URL or not API_KEY:
        raise ApiError("MEMORY_API_URL and MEMORY_API_KEY must be set")
    url = f"{API_URL}/api{path}"
    data = json.dumps(body).encode() if body else None
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY,
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise ApiError(f"API error ({e.code}): {e.read().decode()[:500]}")
    except Exception as e:
        raise ApiError(f"Connection error: {e}")


# ── CLI Commands ───────────────────────────────────────────────────

def cmd_context(args):
    """Get memory-augmented system prompt for a message."""
    result = api_request("POST", "/v1/hook/context", {
        "user_id": args.user_id or USER_ID,
        "message": args.message,
        "max_memories": args.max or 10,
    })
    if result.get("context"):
        print(result["context"])
    else:
        print("(no relevant memories found)", file=sys.stderr)
    if args.json:
        print(json.dumps(result, indent=2))


def cmd_remember(args):
    """Store one or more memories."""
    memories = args.texts
    result = api_request("POST", "/v1/memories", {
        "user_id": args.user_id or USER_ID,
        "memories": memories,
    })
    print(f"Stored {result['stored']} memories")
    for m in result.get("memories", []):
        print(f"  + {m['text']}")


def cmd_recall(args):
    """Retrieve memories for a user."""
    result = api_request("GET", f"/v1/users/{args.user_id or USER_ID}/memories")
    if not result:
        print("No memories found.")
        return
    for m in result:
        active = "active" if m.get("active", True) else "disabled"
        print(f"  [{m['final_score']:.3f}] {m['text']}  ({active}, used {m['usage_count']}x)")


def cmd_process(args):
    """Extract and store memories from a conversation turn."""
    result = api_request("POST", "/v1/hook/process", {
        "user_id": args.user_id or USER_ID,
        "message": args.message,
        "response": args.response,
    })
    print(f"Extracted {result['stored_count']} memories")
    for m in result.get("memories", []):
        print(f"  + {m['text']}")


# ── MCP Server ─────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "memory_get_context",
        "description": "Retrieve relevant memories for a user and return them as context. Call this before generating a response to augment your knowledge about the user. Returns a formatted text block with known facts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "The user's current message or query"},
                "user_id": {"type": "string", "description": "User identifier (optional, uses default)"},
                "max_memories": {"type": "integer", "description": "Maximum memories to retrieve", "default": 10},
            },
            "required": ["message"],
        },
    },
    {
        "name": "memory_store",
        "description": "Store new memories/facts about a user. Use this to remember important information from conversations: preferences, facts, goals, context. Each memory should be a single clear fact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memories": {"type": "array", "items": {"type": "string"}, "description": "List of facts to remember"},
                "user_id": {"type": "string", "description": "User identifier (optional)"},
            },
            "required": ["memories"],
        },
    },
    {
        "name": "memory_recall",
        "description": "List all stored memories for a user with their scores and status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "User identifier (optional)"},
            },
        },
    },
    {
        "name": "memory_process_turn",
        "description": "Automatically extract and store memories from a conversation turn. Call this after generating a response to capture any new information revealed in the exchange.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "The user's message"},
                "response": {"type": "string", "description": "The assistant's response"},
                "user_id": {"type": "string", "description": "User identifier (optional)"},
            },
            "required": ["message", "response"],
        },
    },
]


def handle_mcp_tool_call(name, arguments):
    """Execute an MCP tool call."""
    uid = arguments.get("user_id") or USER_ID

    if name == "memory_get_context":
        result = api_request("POST", "/v1/hook/context", {
            "user_id": uid,
            "message": arguments["message"],
            "max_memories": arguments.get("max_memories", 10),
        })
        text = result.get("context", "(no memories found)")
        if result.get("memories_used"):
            text += f"\n\n[{len(result['memories_used'])} memories injected, {result.get('memories_filtered', 0)} filtered]"
        return [{"type": "text", "text": text}]

    elif name == "memory_store":
        result = api_request("POST", "/v1/memories", {
            "user_id": uid,
            "memories": arguments["memories"],
        })
        return [{"type": "text", "text": f"Stored {result['stored']} memories: {', '.join(m['text'] for m in result.get('memories', []))}"}]

    elif name == "memory_recall":
        result = api_request("GET", f"/v1/users/{uid}/memories")
        if not result:
            return [{"type": "text", "text": "No memories stored for this user."}]
        lines = [f"[{m['final_score']:.3f}] {m['text']} ({'active' if m.get('active') else 'disabled'}, {m['usage_count']}x)" for m in result]
        return [{"type": "text", "text": f"{len(result)} memories:\n" + "\n".join(lines)}]

    elif name == "memory_process_turn":
        result = api_request("POST", "/v1/hook/process", {
            "user_id": uid,
            "message": arguments["message"],
            "response": arguments["response"],
        })
        if result["stored_count"] == 0:
            return [{"type": "text", "text": "No new memories extracted from this exchange."}]
        return [{"type": "text", "text": f"Extracted {result['stored_count']} memories: {', '.join(result.get('extracted', []))}"}]

    return [{"type": "text", "text": f"Unknown tool: {name}"}]


def run_mcp_server():
    """Run as MCP server over stdio (JSON-RPC 2.0).

    MCP's stdio transport is one JSON message per line. Older clients framed
    messages with Content-Length headers, so that is accepted too and answered
    in kind.
    """
    if not API_URL or not API_KEY:
        # Stay up so the tool can report the problem instead of failing to connect.
        print("Warning: MEMORY_API_URL / MEMORY_API_KEY not set; tool calls will fail", file=sys.stderr)

    print(f"Memory Hook MCP server starting (user: {USER_ID})", file=sys.stderr)
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    framed = False

    def read_message():
        """Read the next JSON-RPC message from stdin; None at end of input."""
        nonlocal framed
        while True:
            line = stdin.readline()
            if not line:
                return None
            text = line.decode("utf-8").strip()
            if not text:
                continue
            if text.startswith("{") or text.startswith("["):
                try:
                    return json.loads(text)
                except ValueError:
                    continue
            if text.lower().startswith("content-length:"):
                framed = True
                length = int(text.split(":", 1)[1])
                while stdin.readline().strip():  # skip remaining headers
                    pass
                return json.loads(stdin.read(length).decode("utf-8"))

    def send_message(msg):
        """Send a JSON-RPC message to stdout, in the framing the client uses."""
        body = json.dumps(msg).encode("utf-8")
        if framed:
            stdout.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        else:
            stdout.write(body + b"\n")
        stdout.flush()

    def make_response(req_id, result):
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def make_error(req_id, code, message):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    while True:
        msg = read_message()
        if msg is None:
            break

        if not isinstance(msg, dict):
            continue
        method = msg.get("method", "")
        req_id = msg.get("id")
        params = msg.get("params") or {}

        if method == "initialize":
            send_message(make_response(req_id, {
                "protocolVersion": params.get("protocolVersion") or "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "memory-hook",
                    "version": "1.1.0",
                },
            }))

        elif method.startswith("notifications/"):
            pass  # No response needed for notifications

        elif method == "tools/list":
            send_message(make_response(req_id, {"tools": TOOLS}))

        elif method == "tools/call":
            tool_name = params.get("name", "")
            arguments = params.get("arguments", {})
            try:
                content = handle_mcp_tool_call(tool_name, arguments)
                send_message(make_response(req_id, {"content": content, "isError": False}))
            except Exception as e:
                send_message(make_response(req_id, {
                    "content": [{"type": "text", "text": f"Error: {str(e)}"}],
                    "isError": True,
                }))

        elif method == "ping":
            send_message(make_response(req_id, {}))

        elif req_id is not None:
            send_message(make_error(req_id, -32601, f"Method not found: {method}"))


# ── Claude Code hooks ──────────────────────────────────────────────
#
# Hooks must never break or stall the coding session: every failure is
# swallowed and the process exits 0.

def _block_text(content):
    """Text of a transcript message's content (a string or a list of blocks)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def last_turn_from_transcript(path):
    """(last user prompt, assistant text that followed it) from a Claude Code transcript."""
    message, response = "", []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("isSidechain"):
                continue
            text = _block_text((entry.get("message") or {}).get("content")).strip()
            if not text:
                continue  # tool calls / tool results carry no text
            if entry.get("type") == "user" and not entry.get("isMeta"):
                message, response = text, []
            elif entry.get("type") == "assistant":
                response.append(text)
    return message, "\n".join(response)


def run_hook_prompt(payload):
    """UserPromptSubmit: print relevant memories; Claude Code adds stdout to the context."""
    prompt = (payload.get("prompt") or "").strip()
    if not prompt or prompt.startswith("/"):
        return
    result = api_request("POST", "/v1/hook/context", {
        "user_id": USER_ID, "message": prompt[:8000], "max_memories": 10,
    }, timeout=10)
    if result.get("context"):
        print(result["context"])


def run_hook_stop(payload):
    """Stop: send the finished turn for memory extraction."""
    if payload.get("stop_hook_active") or not payload.get("transcript_path"):
        return
    message, response = last_turn_from_transcript(payload["transcript_path"])
    if not message or not response or message.startswith("/"):
        return
    api_request("POST", "/v1/hook/process", {
        "user_id": USER_ID, "message": message[:8000], "response": response[:32000],
    }, timeout=25)


def run_hook(handler):
    try:
        if API_URL and API_KEY:
            handler(json.loads(sys.stdin.read() or "{}"))
    except Exception as e:
        if os.environ.get("MEMORY_HOOK_DEBUG"):
            print(f"memory hook: {e}", file=sys.stderr)
    sys.exit(0)


# ── Main ───────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="memory-hook",
        description="Memory Hook — Add persistent memory to any AI agent",
    )
    parser.add_argument("--user-id", default=None, help="Override MEMORY_USER_ID")
    sub = parser.add_subparsers(dest="command")

    # serve
    sub.add_parser("serve", help="Run as MCP server")
    sub.add_parser("hook-prompt", help="Claude Code UserPromptSubmit hook (payload on stdin)")
    sub.add_parser("hook-stop", help="Claude Code Stop hook (payload on stdin)")

    # context
    ctx_p = sub.add_parser("context", help="Get memory-augmented system prompt")
    ctx_p.add_argument("message", help="The user message")
    ctx_p.add_argument("--max", type=int, default=10, help="Max memories")
    ctx_p.add_argument("--json", action="store_true", help="Output as JSON")

    # remember
    rem_p = sub.add_parser("remember", help="Store memories")
    rem_p.add_argument("texts", nargs="+", help="Facts to remember")

    # recall
    sub.add_parser("recall", help="List stored memories")

    # process
    proc_p = sub.add_parser("process", help="Extract memories from conversation")
    proc_p.add_argument("--message", required=True, help="User message")
    proc_p.add_argument("--response", required=True, help="Assistant response")

    args = parser.parse_args()

    if args.command == "hook-prompt":
        run_hook(run_hook_prompt)
    if args.command == "hook-stop":
        run_hook(run_hook_stop)
    if args.command == "serve":
        run_mcp_server()
        return
    if not args.command:
        parser.print_help()
        return
    if not API_URL or not API_KEY:
        print("Error: set MEMORY_API_URL and MEMORY_API_KEY", file=sys.stderr)
        sys.exit(1)

    commands = {"context": cmd_context, "remember": cmd_remember, "recall": cmd_recall, "process": cmd_process}
    try:
        commands[args.command](args)
    except ApiError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
