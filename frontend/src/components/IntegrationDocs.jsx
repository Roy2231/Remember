import { useState } from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import {
    Terminal, Download, Copy, Check, BookOpen, Cpu, Plug, GitBranch,
    ArrowRight, Database, MessageSquare, Zap, Shield
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function CodeBlock({ code, language, title }) {
    const [copied, setCopied] = useState(false);
    const handleCopy = () => {
        const el = document.createElement('textarea');
        el.value = code;
        document.body.appendChild(el);
        el.select();
        document.execCommand('copy');
        document.body.removeChild(el);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };
    return (
        <div className="rounded-md border border-zinc-800 overflow-hidden my-3">
            {title && (
                <div className="flex items-center justify-between px-3 py-1.5 bg-zinc-900/80 border-b border-zinc-800">
                    <span className="text-[10px] font-mono text-zinc-500">{title}</span>
                    <button onClick={handleCopy} className="text-zinc-600 hover:text-zinc-300 transition-colors" data-testid={`copy-${title.replace(/\s/g, '-').toLowerCase()}`}>
                        {copied ? <Check size={12} /> : <Copy size={12} />}
                    </button>
                </div>
            )}
            <pre className="p-3 text-[11px] font-mono text-zinc-300 leading-relaxed overflow-x-auto bg-zinc-950">{code}</pre>
        </div>
    );
}

function StepCard({ number, title, children }) {
    return (
        <div className="flex gap-4 mb-6">
            <div className="w-7 h-7 rounded-full bg-blue-500/10 border border-blue-500/20 flex items-center justify-center shrink-0 mt-0.5">
                <span className="text-xs font-mono font-bold text-blue-400">{number}</span>
            </div>
            <div className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-zinc-200 font-heading mb-2">{title}</h3>
                <div className="text-sm text-zinc-400 leading-relaxed">{children}</div>
            </div>
        </div>
    );
}

export default function IntegrationDocs() {
    return (
        <div className="flex-1 h-full flex flex-col overflow-hidden" data-testid="integration-docs">
            <ScrollArea className="flex-1">
                <div className="max-w-3xl mx-auto px-6 py-8">
                    {/* Header */}
                    <div className="mb-8">
                        <div className="flex items-center gap-2 mb-1">
                            <Plug size={20} className="text-blue-400" />
                            <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Integration Guide</h1>
                        </div>
                        <p className="text-sm text-zinc-400 leading-relaxed mt-2">
                            Add persistent memory to any AI agent. The Memory Hook intercepts conversations, extracts key facts,
                            and injects relevant context as a system prompt prefix — effectively extending the context window with
                            long-term memory.
                        </p>
                        <div className="flex items-center gap-2 mt-4">
                            <Badge className="text-[10px] px-2 py-0.5 border-emerald-500/30 bg-emerald-500/10 text-emerald-400" variant="outline">MCP Compatible</Badge>
                            <Badge className="text-[10px] px-2 py-0.5 border-blue-500/30 bg-blue-500/10 text-blue-400" variant="outline">CLI Tool</Badge>
                            <Badge className="text-[10px] px-2 py-0.5 border-violet-500/30 bg-violet-500/10 text-violet-400" variant="outline">REST API</Badge>
                        </div>
                    </div>

                    {/* How it works */}
                    <div className="mb-10 p-4 bg-zinc-900/50 border border-zinc-800 rounded-md">
                        <h2 className="text-xs tracking-[0.15em] uppercase font-semibold text-zinc-500 mb-3">How It Works</h2>
                        <div className="flex items-center gap-2 flex-wrap text-xs text-zinc-400">
                            <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-zinc-800 rounded-md">
                                <MessageSquare size={12} className="text-blue-400" />
                                <span>User Message</span>
                            </div>
                            <ArrowRight size={14} className="text-zinc-600" />
                            <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-zinc-800 rounded-md">
                                <Database size={12} className="text-emerald-400" />
                                <span>Recall Memories</span>
                            </div>
                            <ArrowRight size={14} className="text-zinc-600" />
                            <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-zinc-800 rounded-md">
                                <Zap size={12} className="text-amber-400" />
                                <span>Inject Context</span>
                            </div>
                            <ArrowRight size={14} className="text-zinc-600" />
                            <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-zinc-800 rounded-md">
                                <Cpu size={12} className="text-violet-400" />
                                <span>AI Responds</span>
                            </div>
                            <ArrowRight size={14} className="text-zinc-600" />
                            <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-zinc-800 rounded-md">
                                <Database size={12} className="text-emerald-400" />
                                <span>Extract & Store</span>
                            </div>
                        </div>
                    </div>

                    {/* Quick Start */}
                    <div className="mb-10">
                        <h2 className="text-lg font-heading font-semibold text-zinc-100 mb-5">Quick Start</h2>

                        <StepCard number="1" title="Get your API key">
                            <p>Go to the <a href="/dashboard" className="text-blue-400 hover:text-blue-300 underline underline-offset-2" data-testid="link-to-dashboard">Developer Dashboard</a> and create an API key under the API Keys tab.</p>
                        </StepCard>

                        <StepCard number="2" title="Download the hook script">
                            <p className="mb-2">Download the single-file Python script (no dependencies required):</p>
                            <CodeBlock
                                title="Terminal"
                                code={`curl -o memory_hook.py "${BACKEND_URL}/api/v1/hook/install"\nchmod +x memory_hook.py`}
                            />
                        </StepCard>

                        <StepCard number="3" title="Configure environment">
                            <CodeBlock
                                title=".env or shell"
                                code={`export MEMORY_API_URL="${BACKEND_URL}"\nexport MEMORY_API_KEY="mk_live_your_key_here"\nexport MEMORY_USER_ID="my_project"`}
                            />
                        </StepCard>
                    </div>

                    {/* Integration Tabs */}
                    <div className="mb-10">
                        <h2 className="text-lg font-heading font-semibold text-zinc-100 mb-4">Setup Guide</h2>

                        <Tabs defaultValue="claude" className="w-full">
                            <TabsList className="bg-zinc-900 border border-zinc-800 rounded-md p-0.5 w-full">
                                <TabsTrigger value="claude" className="flex-1 text-xs data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="docs-tab-claude">
                                    Claude Code
                                </TabsTrigger>
                                <TabsTrigger value="emergent" className="flex-1 text-xs data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="docs-tab-emergent">
                                    Emergent
                                </TabsTrigger>
                                <TabsTrigger value="cli" className="flex-1 text-xs data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="docs-tab-cli">
                                    CLI
                                </TabsTrigger>
                                <TabsTrigger value="api" className="flex-1 text-xs data-[state=active]:bg-zinc-800 data-[state=active]:text-zinc-200 text-zinc-500 rounded-sm" data-testid="docs-tab-api">
                                    REST API
                                </TabsTrigger>
                            </TabsList>

                            <TabsContent value="claude" className="mt-4">
                                <div className="space-y-4">
                                    <p className="text-sm text-zinc-400">
                                        The Memory Hook runs as an <strong className="text-zinc-200">MCP (Model Context Protocol) server</strong> that
                                        Claude Code connects to automatically. Claude gets access to memory tools and can recall/store
                                        memories during conversations.
                                    </p>

                                    <h3 className="text-sm font-semibold text-zinc-200">1. Add to MCP configuration</h3>
                                    <CodeBlock
                                        title="~/.claude/mcp_servers.json"
                                        code={`{
  "memory-hook": {
    "command": "python3",
    "args": ["/path/to/memory_hook.py", "serve"],
    "env": {
      "MEMORY_API_URL": "${BACKEND_URL}",
      "MEMORY_API_KEY": "mk_live_your_key_here",
      "MEMORY_USER_ID": "my_project"
    }
  }
}`}
                                    />

                                    <h3 className="text-sm font-semibold text-zinc-200">2. Available tools in Claude Code</h3>
                                    <p className="text-sm text-zinc-400 mb-2">Once configured, Claude Code will have these tools:</p>
                                    <div className="space-y-2">
                                        {[
                                            { name: 'memory_get_context', desc: 'Retrieves relevant memories and returns them as context text. Call before generating responses.' },
                                            { name: 'memory_store', desc: 'Stores new facts/memories about the user. Pass an array of strings.' },
                                            { name: 'memory_recall', desc: 'Lists all stored memories with scores and status.' },
                                            { name: 'memory_process_turn', desc: 'Extracts and stores memories from a message/response pair.' },
                                        ].map(t => (
                                            <div key={t.name} className="flex gap-2 p-2 bg-zinc-900/50 border border-zinc-800 rounded-md">
                                                <code className="text-[11px] font-mono text-blue-400 shrink-0">{t.name}</code>
                                                <span className="text-[11px] text-zinc-500">{t.desc}</span>
                                            </div>
                                        ))}
                                    </div>

                                    <h3 className="text-sm font-semibold text-zinc-200 mt-4">3. Automatic behavior</h3>
                                    <p className="text-sm text-zinc-400">
                                        Claude Code will automatically call <code className="text-[11px] font-mono text-blue-400 bg-zinc-900 px-1 rounded">memory_get_context</code> before responding
                                        and <code className="text-[11px] font-mono text-blue-400 bg-zinc-900 px-1 rounded">memory_process_turn</code> after each exchange.
                                        The system prompt is augmented with:
                                    </p>
                                    <CodeBlock
                                        title="Injected system prompt"
                                        code={`[Memory Context - The following are known facts about this user:]
- User prefers TypeScript over JavaScript (confidence: 0.82)
- User works on a React + FastAPI stack (confidence: 0.75)
- User's project is called "Nexus" (confidence: 0.91)
[End Memory Context]`}
                                    />
                                </div>
                            </TabsContent>

                            <TabsContent value="emergent" className="mt-4">
                                <div className="space-y-4">
                                    <p className="text-sm text-zinc-400">
                                        For <strong className="text-zinc-200">Emergent</strong>, use the Memory Hook as a pre/post processing step
                                        in your agent's system prompt or via the REST API.
                                    </p>

                                    <h3 className="text-sm font-semibold text-zinc-200">Option 1: System Prompt Injection</h3>
                                    <p className="text-sm text-zinc-400">Add to your Emergent agent's system prompt instructions:</p>
                                    <CodeBlock
                                        title="Emergent System Prompt Addition"
                                        code={`Before responding to any user message, call the memory context API:
POST ${BACKEND_URL}/api/v1/hook/context
Headers: X-API-Key: your_key
Body: { "user_id": "{{user_id}}", "message": "{{user_message}}" }

Prepend the returned "context" to your system knowledge.

After each response, extract memories:
POST ${BACKEND_URL}/api/v1/hook/process
Headers: X-API-Key: your_key
Body: { "user_id": "{{user_id}}", "message": "{{user_message}}", "response": "{{your_response}}" }`}
                                    />

                                    <h3 className="text-sm font-semibold text-zinc-200">Option 2: MCP Server</h3>
                                    <p className="text-sm text-zinc-400">If your Emergent setup supports MCP, configure the same way as Claude Code.</p>
                                </div>
                            </TabsContent>

                            <TabsContent value="cli" className="mt-4">
                                <div className="space-y-4">
                                    <p className="text-sm text-zinc-400">Use the CLI for manual memory management or scripting:</p>

                                    <CodeBlock title="Get context for a message" code={`python memory_hook.py context "Help me refactor the auth module"`} />
                                    <CodeBlock title="Store memories" code={`python memory_hook.py remember "User prefers async/await" "Project uses PostgreSQL"`} />
                                    <CodeBlock title="Recall all memories" code={`python memory_hook.py recall`} />
                                    <CodeBlock title="Process a conversation turn" code={`python memory_hook.py process \\\n  --message "I switched from REST to GraphQL" \\\n  --response "That's a significant change! GraphQL gives you..."`} />
                                    <CodeBlock title="Run MCP server" code={`python memory_hook.py serve`} />
                                </div>
                            </TabsContent>

                            <TabsContent value="api" className="mt-4">
                                <div className="space-y-4">
                                    <p className="text-sm text-zinc-400">Direct REST API for custom integrations:</p>

                                    <h3 className="text-sm font-semibold text-zinc-200">Get Memory Context</h3>
                                    <CodeBlock
                                        title="POST /api/v1/hook/context"
                                        code={`curl -X POST ${BACKEND_URL}/api/v1/hook/context \\
  -H "X-API-Key: mk_live_your_key" \\
  -H "Content-Type: application/json" \\
  -d '{
    "user_id": "user_123",
    "message": "Help me with React hooks",
    "max_memories": 10
  }'

# Response:
{
  "context": "[Memory Context...]\\n- User prefers functional components...",
  "memories_used": [{"id": "...", "text": "...", "score": 0.82}],
  "memories_available": 15,
  "memories_filtered": 3
}`}
                                    />

                                    <h3 className="text-sm font-semibold text-zinc-200">Process Conversation Turn</h3>
                                    <CodeBlock
                                        title="POST /api/v1/hook/process"
                                        code={`curl -X POST ${BACKEND_URL}/api/v1/hook/process \\
  -H "X-API-Key: mk_live_your_key" \\
  -H "Content-Type: application/json" \\
  -d '{
    "user_id": "user_123",
    "message": "I just migrated to Next.js 15",
    "response": "Great choice! Next.js 15 brings..."
  }'

# Response:
{
  "extracted": ["User migrated to Next.js 15"],
  "stored_count": 1,
  "memories": [{"id": "...", "text": "User migrated to Next.js 15"}]
}`}
                                    />

                                    <h3 className="text-sm font-semibold text-zinc-200">Store Memories Directly</h3>
                                    <CodeBlock
                                        title="POST /api/v1/memories"
                                        code={`curl -X POST ${BACKEND_URL}/api/v1/memories \\
  -H "X-API-Key: mk_live_your_key" \\
  -H "Content-Type: application/json" \\
  -d '{
    "user_id": "user_123",
    "memories": ["Prefers dark mode", "Uses VS Code"]
  }'`}
                                    />
                                </div>
                            </TabsContent>
                        </Tabs>
                    </div>

                    {/* Download Section */}
                    <div className="mb-10 p-5 bg-zinc-900/50 border border-zinc-800 rounded-md">
                        <div className="flex items-center justify-between">
                            <div>
                                <h3 className="text-sm font-semibold text-zinc-200 font-heading">Download Memory Hook</h3>
                                <p className="text-xs text-zinc-500 mt-1">Single Python file, no dependencies. Works with Python 3.7+.</p>
                            </div>
                            <a
                                href={`${BACKEND_URL}/api/v1/hook/install`}
                                download="memory_hook.py"
                                className="inline-flex items-center gap-1.5 px-4 py-2 bg-zinc-100 text-zinc-900 hover:bg-zinc-300 rounded-md text-xs font-medium transition-colors"
                                data-testid="download-hook-button"
                            >
                                <Download size={13} />
                                memory_hook.py
                            </a>
                        </div>
                    </div>

                    <div className="pb-8 text-center">
                        <p className="text-xs text-zinc-700">Need help? Check the <a href="/dashboard" className="text-zinc-500 hover:text-zinc-300 underline">Dashboard</a> for API keys and user data.</p>
                    </div>
                </div>
            </ScrollArea>
        </div>
    );
}
