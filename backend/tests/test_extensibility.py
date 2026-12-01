"""LLM providers, plugins, data connectors and the coding-tool hook script."""
import asyncio
import io
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

import connectors
import llm
import plugins
from connectors.__main__ import run as run_import
from llm.http_providers import AnthropicProvider, GeminiProvider, OpenAICompatibleProvider

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "backend" / "static" / "memory_hook.py"


def ask(provider, **kw):
    return asyncio.run(provider.complete(model="m1", system="be brief", prompt="hi", **kw))


def recording_transport(reply, seen, status=200):
    def handler(request):
        seen.append(request)
        return httpx.Response(status, json=reply)
    return httpx.MockTransport(handler)


# ── LLM providers ──────────────────────────────────────────────────

def test_openai_compatible_provider_wire_format(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://llm.local/v1/")
    monkeypatch.setenv("LLM_API_KEY", "sk-test")
    seen = []
    provider = OpenAICompatibleProvider(
        "custom", key_env="LLM_API_KEY", base_url_env="LLM_BASE_URL", models_env="LLM_MODELS",
        transport=recording_transport({"choices": [{"message": {"content": "hello"}}]}, seen))

    assert provider.is_configured()
    assert ask(provider) == "hello"
    req = seen[0]
    assert str(req.url) == "http://llm.local/v1/chat/completions"
    assert req.headers["authorization"] == "Bearer sk-test"
    body = json.loads(req.content)
    assert body["model"] == "m1"
    assert body["messages"] == [{"role": "system", "content": "be brief"}, {"role": "user", "content": "hi"}]


def test_anthropic_and_gemini_wire_formats(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "ak")
    monkeypatch.setenv("GEMINI_API_KEY", "gk")
    seen = []
    anthropic = AnthropicProvider(transport=recording_transport(
        {"content": [{"type": "text", "text": "from claude"}], "stop_reason": "end_turn"}, seen))
    assert ask(anthropic) == "from claude"
    assert seen[0].url.path == "/v1/messages"
    assert seen[0].headers["x-api-key"] == "ak"
    body = json.loads(seen[0].content)
    assert body["system"] == "be brief" and body["max_tokens"] > 0

    gemini = GeminiProvider(transport=recording_transport(
        {"candidates": [{"content": {"parts": [{"text": "from gemini"}]}}]}, seen))
    assert ask(gemini) == "from gemini"
    assert seen[1].url.path == "/v1beta/models/m1:generateContent"
    assert seen[1].headers["x-goog-api-key"] == "gk"


def test_provider_errors_become_llm_errors(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk")
    provider = OpenAICompatibleProvider(
        "openai", key_env="OPENAI_API_KEY", default_base_url="https://api.openai.com/v1",
        transport=recording_transport({"error": "bad key"}, [], status=401))
    with pytest.raises(llm.LLMError, match="HTTP 401"):
        ask(provider)


def test_hosted_provider_needs_its_key_and_local_one_needs_pointing_at(monkeypatch):
    hosted = OpenAICompatibleProvider("openai", key_env="OPENAI_API_KEY",
                                      default_base_url="https://api.openai.com/v1")
    local = OpenAICompatibleProvider("ollama", base_url_env="OLLAMA_BASE_URL", models_env="OLLAMA_MODELS",
                                     default_base_url="http://localhost:11434/v1")
    assert not hosted.is_configured() and not local.is_configured()
    monkeypatch.setenv("OPENAI_API_KEY", "sk")
    monkeypatch.setenv("OLLAMA_MODELS", "llama3.2:3b, qwen2.5")
    assert hosted.is_configured() and local.is_configured()
    assert [m["model"] for m in local.models()] == ["llama3.2:3b", "qwen2.5"]


class EchoProvider(llm.LLMProvider):
    name = "echo"

    def models(self):
        return [{"model": "tiny", "label": "Echo Tiny"}]

    async def complete(self, *, model, system, prompt, purpose="chat"):
        return f"{model}|{purpose}|{prompt}"


@pytest.fixture
def echo():
    llm.register_provider(EchoProvider())
    yield
    llm._providers.pop("echo", None)


def test_registered_provider_shows_up_and_is_routable(echo, monkeypatch):
    assert llm.available_models()["echo:tiny"]["label"] == "Echo Tiny"
    assert llm.is_known_model("echo:anything:with:colons")
    assert not llm.is_known_model("nobody:model") and not llm.is_known_model("nope")
    out = asyncio.run(llm.complete(system="s", prompt="p", model="echo:llama3.2:3b", purpose="scorer"))
    assert out == "llama3.2:3b|scorer|p"

    monkeypatch.setenv("REMEMBER_DEFAULT_MODEL", "echo:tiny")
    assert llm.default_model() == llm.default_extractor_model() == "echo:tiny"
    # An unknown id falls back to the default rather than failing the request.
    assert asyncio.run(llm.complete(system="s", prompt="p", model="gone")) == "tiny|chat|p"


def test_no_provider_configured_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(llm, "_providers", {})
    assert llm.available_models() == {}
    with pytest.raises(llm.LLMError, match="No LLM provider is configured"):
        llm.resolve("gpt-4o-mini")


def test_agent_can_use_a_plugin_model_end_to_end(client, auth, echo):
    listed = {m["id"] for m in client.get("/api/models").json()}
    assert {"echo:tiny", "gpt-4o-mini"} <= listed

    agent = client.post("/api/agents", json={"name": "local", "extractor_model": "echo:tiny"}, headers=auth)
    assert agent.status_code == 200, agent.text
    key = {"X-API-Key": agent.json()["api_key"]}
    res = client.post("/api/v1/chat", json={"user_id": "u1", "message": "hello there"}, headers=key)
    assert res.status_code == 200, res.text
    assert res.json()["response"] == "tiny|chat|hello there"

    # No model given: the server default is filled in.
    assert client.post("/api/agents", json={"name": "d"}, headers=auth).json()["extractor_model"]


def test_plugins_load_from_env_and_bad_ones_do_not_crash(tmp_path, monkeypatch):
    (tmp_path / "my_remember_plugin.py").write_text(
        "import connectors\nconnectors.register_source('shout', lambda loc, **o: [loc.upper()], 'test')\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setenv("REMEMBER_PLUGINS", "my_remember_plugin, does_not_exist_plugin")
    monkeypatch.setattr(plugins, "_loaded", [])
    assert "my_remember_plugin" in plugins.load_plugins()
    assert list(connectors.get_source("shout")("abc")) == ["ABC"]
    connectors._sources.pop("shout")


# ── Data connectors ────────────────────────────────────────────────

def test_builtin_connectors(tmp_path):
    txt = tmp_path / "notes.md"
    txt.write_text("First fact\n\n\nSecond fact\nstill second\n")
    assert list(connectors.load_text(txt)) == ["First fact", "Second fact", "still second"]
    assert list(connectors.load_text(txt, paragraphs=True)) == ["First fact", "Second fact still second"]

    csv_file = tmp_path / "c.csv"
    csv_file.write_text("name,notes,plan\nAda,Likes tea,pro\nBob,,free\n")
    assert list(connectors.load_csv(csv_file, fields=["notes"])) == ["Likes tea"]
    assert list(connectors.load_csv(csv_file, fields=["name", "plan"])) == ["name: Ada; plan: pro", "name: Bob; plan: free"]

    jl = tmp_path / "d.jsonl"
    jl.write_text('{"text": "A"}\n\n{"text": "B", "x": 1}\n')
    assert list(connectors.load_jsonl(jl, fields=["text"])) == ["A", "B"]

    js = tmp_path / "d.json"
    js.write_text('["plain", {"fact": "from object"}]')
    assert list(connectors.load_json(js, fields=["fact"])) == ["plain", "from object"]


def test_import_cli_batches_into_the_real_api(client, api_key, tmp_path):
    data = tmp_path / "facts.txt"
    data.write_text("\n".join(f"Fact number {i}" for i in range(120)) + "\nFact number 0\n")

    def post(api_url, key, user_id, batch):
        assert len(batch) <= 50
        res = client.post("/api/v1/memories", json={"user_id": user_id, "memories": batch},
                          headers={"X-API-Key": key})
        assert res.status_code == 200, res.text
        return res.json()

    out = io.StringIO()
    code = run_import(["text", str(data), "--user-id", "import_user", "--api-url", "http://x",
                       "--api-key", api_key["X-API-Key"]], post=post, out=out)
    assert code == 0
    assert "Read 121, stored 120" in out.getvalue()
    assert len(client.get("/api/v1/users/import_user/memories", headers=api_key).json()) == 120

    out = io.StringIO()
    assert run_import(["text", str(data), "--user-id", "u", "--dry-run", "--limit", "2"], out=out) == 0
    assert "2 memories would be sent" in out.getvalue()


# ── Coding-tool hook script ────────────────────────────────────────

def run_hook_script(args, stdin="", env=None):
    base = {"PATH": "/usr/bin:/bin", "MEMORY_API_URL": "", "MEMORY_API_KEY": ""}
    return subprocess.run([sys.executable, str(HOOK), *args], input=stdin, capture_output=True,
                          text=True, timeout=20, env={**base, **(env or {})})


def test_plugin_copy_of_hook_script_is_in_sync():
    assert (REPO / "integrations" / "claude-code" / "memory_hook.py").read_text() == HOOK.read_text(), \
        "run: cp backend/static/memory_hook.py integrations/claude-code/memory_hook.py"


def test_mcp_server_speaks_newline_delimited_json():
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "memory_recall", "arguments": {}}},
    ]
    proc = run_hook_script(["serve"], stdin="".join(json.dumps(r) + "\n" for r in requests))
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3]
    assert replies[0]["result"]["protocolVersion"] == "2025-06-18"
    assert {t["name"] for t in replies[1]["result"]["tools"]} >= {"memory_get_context", "memory_store"}
    # Unconfigured: the call reports an error but the server keeps running.
    assert replies[2]["result"]["isError"] is True


def test_mcp_server_still_accepts_content_length_framing():
    body = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"})
    proc = run_hook_script(["serve"], stdin=f"Content-Length: {len(body)}\r\n\r\n{body}")
    assert proc.stdout.startswith("Content-Length: ")
    # (text-mode capture folds \r\n into \n)
    assert json.loads(proc.stdout.split("\n\n", 1)[1])["id"] == 7


def test_hooks_never_block_the_session(tmp_path):
    # Not configured, garbage input, unreachable server: always exit 0 and print nothing.
    assert run_hook_script(["hook-prompt"], stdin="not json").returncode == 0
    dead = {"MEMORY_API_URL": "http://127.0.0.1:9", "MEMORY_API_KEY": "k"}
    proc = run_hook_script(["hook-prompt"], stdin=json.dumps({"prompt": "hello"}), env=dead)
    assert (proc.returncode, proc.stdout) == (0, "")
    proc = run_hook_script(["hook-stop"], stdin=json.dumps({"transcript_path": str(tmp_path / "nope")}), env=dead)
    assert (proc.returncode, proc.stdout) == (0, "")


def test_transcript_parsing_finds_the_last_turn(tmp_path):
    sys.path.insert(0, str(HOOK.parent))
    try:
        import memory_hook
    finally:
        sys.path.pop(0)
    entries = [
        {"type": "user", "message": {"role": "user", "content": "old question"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "old answer"}]}},
        {"type": "user", "message": {"role": "user", "content": "I prefer pnpm over npm"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "Noted."}, {"type": "tool_use", "id": "t", "name": "Bash", "input": {}}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "ok"}]}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Switched to pnpm."}]}},
        {"type": "summary", "summary": "x"},
    ]
    path = tmp_path / "t.jsonl"
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\nnot json\n")
    assert memory_hook.last_turn_from_transcript(path) == ("I prefer pnpm over npm", "Noted.\nSwitched to pnpm.")


def test_hooks_round_trip_against_an_http_server(tmp_path):
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            received.append((self.path, self.headers["X-API-Key"], body))
            reply = json.dumps({"context": "[Memory Context]\n- Prefers pnpm", "stored_count": 1}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = {"MEMORY_API_URL": f"http://127.0.0.1:{server.server_port}", "MEMORY_API_KEY": "mk_test",
           "MEMORY_USER_ID": "proj"}
    try:
        proc = run_hook_script(["hook-prompt"], stdin=json.dumps({"prompt": "which package manager?"}), env=env)
        assert proc.returncode == 0 and "Prefers pnpm" in proc.stdout

        transcript = tmp_path / "t.jsonl"
        transcript.write_text("\n".join(json.dumps(e) for e in [
            {"type": "user", "message": {"content": "use pnpm from now on"}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "Will do."}]}},
        ]))
        proc = run_hook_script(["hook-stop"], stdin=json.dumps({"transcript_path": str(transcript)}), env=env)
        assert (proc.returncode, proc.stdout) == (0, "")
    finally:
        server.shutdown()

    assert received[0] == ("/api/v1/hook/context", "mk_test",
                           {"user_id": "proj", "message": "which package manager?", "max_memories": 10})
    assert received[1] == ("/api/v1/hook/process", "mk_test",
                           {"user_id": "proj", "message": "use pnpm from now on", "response": "Will do."})
