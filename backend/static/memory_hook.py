#!/usr/bin/env python3
"""
Memory Hook — CLI & MCP Server for AI Memory Integration

Adds persistent memory to any AI agent (Claude Code, Emergent, etc.)
by intercepting conversations and injecting relevant context.

Usage:
    # As MCP server (for Claude Code)
    python memory_hook.py serve

    # CLI commands
    python memory_hook.py context "What should I work on today?"
    python memory_hook.py remember "User prefers TypeScript"
    python memory_hook.py recall "programming preferences"
    python memory_hook.py process --message "I love Python" --response "Great choice!"

Configuration (environment variables):
    MEMORY_API_URL    — Your Memory System API URL (required)
    MEMORY_API_KEY    — Your API key from the dashboard (required)
    MEMORY_USER_ID    — Default user identifier (required)

Claude Code setup (~/.claude/mcp_servers.json):
    {
        "memory-hook": {
            "command": "python3",
            "args": ["/path/to/memory_hook.py", "serve"],
            "env": {
                "MEMORY_API_URL": "https://your-app.example.com",
                "MEMORY_API_KEY": "mk_live_...",
                "MEMORY_USER_ID": "my_project"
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


def api_request(method, path, body=None):
    """Make an API request to the Memory System."""
    url = f"{API_URL}/api{path}"
    data = json.dumps(body).encode() if body else None
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY,
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        print(f"API Error ({e.code}): {err}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Connection error: {e}", file=sys.stderr)
        sys.exit(1)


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
    """Run as MCP server over stdio (JSON-RPC 2.0)."""
    if not API_URL or not API_KEY:
        print("Error: MEMORY_API_URL and MEMORY_API_KEY must be set", file=sys.stderr)
        sys.exit(1)

    print(f"Memory Hook MCP server starting (user: {USER_ID})", file=sys.stderr)

    def read_message():
        """Read a JSON-RPC message from stdin."""
        headers = {}
        while True:
            line = sys.stdin.readline()
            if not line:
                return None
            line = line.strip()
            if line == "":
                break
            if ": " in line:
                k, v = line.split(": ", 1)
                headers[k] = v
        length = int(headers.get("Content-Length", 0))
        if length == 0:
            return None
        body = sys.stdin.read(length)
        return json.loads(body)

    def send_message(msg):
        """Send a JSON-RPC message to stdout."""
        body = json.dumps(msg)
        sys.stdout.write(f"Content-Length: {len(body)}\r\n\r\n{body}")
        sys.stdout.flush()

    def make_response(req_id, result):
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def make_error(req_id, code, message):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    while True:
        msg = read_message()
        if msg is None:
            break

        method = msg.get("method", "")
        req_id = msg.get("id")
        params = msg.get("params", {})

        if method == "initialize":
            send_message(make_response(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "memory-hook",
                    "version": "1.0.0",
                },
            }))

        elif method == "notifications/initialized":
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


# ── Main ───────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="memory-hook",
        description="Memory Hook — Add persistent memory to any AI agent",
    )
    parser.add_argument("--user-id", default=None, help="Override MEMORY_USER_ID")
    sub = parser.add_subparsers(dest="command")

    # serve
    sub.add_parser("serve", help="Run as MCP server (for Claude Code)")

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

    if not API_URL:
        print("Error: Set MEMORY_API_URL environment variable", file=sys.stderr)
        sys.exit(1)
    if not API_KEY and args.command != "serve":
        print("Error: Set MEMORY_API_KEY environment variable", file=sys.stderr)
        sys.exit(1)

    if args.command == "serve":
        run_mcp_server()
    elif args.command == "context":
        cmd_context(args)
    elif args.command == "remember":
        cmd_remember(args)
    elif args.command == "recall":
        cmd_recall(args)
    elif args.command == "process":
        cmd_process(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
