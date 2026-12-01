import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';
import { BACKEND_URL, PUBLIC_API_URL, api } from '@/lib/api';
import { Badge, Card, CodeBlock, Page, PageHeader, Tabs } from '@/components/ui';

const ENV = `export MEMORY_API_URL=${PUBLIC_API_URL}
export MEMORY_API_KEY=mk_live_...
export MEMORY_USER_ID=my_project      # memories are kept per user id`;

const TOOLS = {
    claude: {
        label: 'Claude Code',
        intro: 'The plugin adds relevant memories to every prompt and captures new ones when a turn ends. Nothing for the model to remember to do.',
        blocks: [
            { title: 'shell — before starting Claude Code', code: ENV },
            { title: 'in Claude Code', code: '/plugin marketplace add Roy2231/remember\n/plugin install remember@remember' },
        ],
    },
    mcp: {
        label: 'Other coding tools (MCP)',
        intro: 'Cursor, Windsurf, Cline, Codex CLI, Gemini CLI, VS Code and others can run the hook script as an MCP server. Where this JSON goes differs per tool.',
        blocks: [
            { title: 'MCP server config', code: `{
  "mcpServers": {
    "remember": {
      "command": "python3",
      "args": ["/absolute/path/to/memory_hook.py", "serve"],
      "env": {
        "MEMORY_API_URL": "${PUBLIC_API_URL}",
        "MEMORY_API_KEY": "mk_live_...",
        "MEMORY_USER_ID": "my_project"
      }
    }
  }
}` },
            { title: 'add to the tool’s rules file (AGENTS.md, .cursorrules, …)', code: 'Before answering, call memory_get_context with the user\'s message.\nWhen you learn a lasting fact or preference, call memory_store.' },
        ],
    },
    cli: {
        label: 'Command line',
        intro: 'The same script works as a plain CLI, for shell scripts or any tool that can run a command.',
        blocks: [
            { title: 'shell', code: `${ENV}

python memory_hook.py remember "Uses pnpm, not npm"
python memory_hook.py context "Which package manager should I use?"
python memory_hook.py recall` },
        ],
    },
    http: {
        label: 'HTTP API',
        intro: 'Call the API from your own app or agent. Every request names the end user it is about.',
        blocks: [
            { title: 'store memories', code: `curl -X POST ${PUBLIC_API_URL}/api/v1/memories \\
  -H "X-API-Key: $MEMORY_API_KEY" -H "Content-Type: application/json" \\
  -d '{"user_id": "user_42", "memories": ["Prefers TypeScript"]}'` },
            { title: 'chat with memory', code: `curl -X POST ${PUBLIC_API_URL}/api/v1/chat \\
  -H "X-API-Key: $MEMORY_API_KEY" -H "Content-Type: application/json" \\
  -d '{"user_id": "user_42", "message": "What should I use for my new project?"}'` },
            { title: 'bring your own model: get context, then report the turn', code: `curl -X POST ${PUBLIC_API_URL}/api/v1/hook/context \\
  -H "X-API-Key: $MEMORY_API_KEY" -H "Content-Type: application/json" \\
  -d '{"user_id": "user_42", "message": "..."}'

curl -X POST ${PUBLIC_API_URL}/api/v1/hook/process \\
  -H "X-API-Key: $MEMORY_API_KEY" -H "Content-Type: application/json" \\
  -d '{"user_id": "user_42", "message": "...", "response": "..."}'` },
        ],
    },
};

const PROVIDERS = [
    ['OpenAI', 'OPENAI_API_KEY'],
    ['Anthropic', 'ANTHROPIC_API_KEY'],
    ['Gemini', 'GEMINI_API_KEY'],
    ['Ollama (local)', 'OLLAMA_MODELS=llama3.2'],
    ['Any OpenAI-compatible server', 'LLM_BASE_URL + LLM_MODELS'],
];

export default function Integrations() {
    const [tool, setTool] = useState('claude');
    const [models, setModels] = useState(null);
    useEffect(() => { api.get('/models').then((r) => setModels(r.data)).catch(() => setModels([])); }, []);

    const current = TOOLS[tool];
    const needsScript = tool === 'mcp' || tool === 'cli';

    return (
        <Page>
            <PageHeader title="Integrations" description="Give your coding tools and your own agents a memory, and choose which language model powers it." />

            <section>
                <h2 className="mb-1 text-base font-semibold">Connect a tool</h2>
                <p className="mb-3 text-sm text-muted">
                    Every option needs an API key — <Link to="/keys" className="font-medium text-accent hover:underline">create one</Link> — and sends prompts and replies to this server.
                </p>
                <Card>
                    <Tabs className="px-3" value={tool} onChange={setTool} tabs={Object.entries(TOOLS).map(([id, t]) => ({ id, label: t.label }))} />
                    <div className="space-y-4 p-5">
                        <p className="text-sm text-muted">{current.intro}</p>
                        {needsScript && (
                            <a href={`${BACKEND_URL}/api/v1/hook/install`} className="inline-flex items-center gap-2 rounded-md border border-line px-3 py-1.5 text-sm font-medium hover:bg-sunken">
                                <Download size={14} /> Download memory_hook.py
                                <span className="font-normal text-muted">one file, no dependencies</span>
                            </a>
                        )}
                        {current.blocks.map((b) => <CodeBlock key={b.title} title={b.title} code={b.code} />)}
                    </div>
                </Card>
            </section>

            <section className="mt-8">
                <h2 className="mb-1 text-base font-semibold">Language models</h2>
                <p className="mb-3 text-sm text-muted">Models are configured with environment variables on the server. Set one or more and restart it.</p>
                <div className="grid gap-4 lg:grid-cols-2">
                    <Card className="p-5">
                        <div className="label mb-3">Available on this server</div>
                        {models === null ? null : models.length === 0 ? (
                            <p className="text-sm text-warn">None yet. Chat and memory extraction will not work until one is configured.</p>
                        ) : (
                            <ul className="space-y-2">
                                {models.map((m) => (
                                    <li key={m.id} className="flex items-center justify-between gap-3 text-sm">
                                        <span>{m.label} {m.default && <Badge tone="accent">default</Badge>}</span>
                                        <code className="text-xs text-muted">{m.id}</code>
                                    </li>
                                ))}
                            </ul>
                        )}
                    </Card>
                    <Card className="p-5">
                        <div className="label mb-3">How to add one</div>
                        <ul className="space-y-2">
                            {PROVIDERS.map(([name, env]) => (
                                <li key={name} className="flex items-center justify-between gap-3 text-sm">
                                    <span>{name}</span>
                                    <code className="text-xs text-muted">{env}</code>
                                </li>
                            ))}
                        </ul>
                        <p className="mt-3 text-sm text-muted">
                            Custom providers can be added as plugins. <a href="https://github.com/Roy2231/remember/blob/main/docs/extending.md" className="font-medium text-accent hover:underline">Read the guide</a>
                        </p>
                    </Card>
                </div>
            </section>
        </Page>
    );
}
