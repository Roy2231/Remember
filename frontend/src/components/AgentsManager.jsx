import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Bot, Plus, Trash2, Key, Copy, Check, Activity } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function AgentsManager() {
    const [agents, setAgents] = useState([]);
    const [newName, setNewName] = useState('');
    const [newDesc, setNewDesc] = useState('');
    const [copiedKey, setCopiedKey] = useState(null);

    const fetchAgents = useCallback(async () => {
        try {
            const res = await axios.get(`${API}/agents`, { withCredentials: true });
            setAgents(res.data);
        } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { fetchAgents(); }, [fetchAgents]);

    const handleCreate = async () => {
        if (!newName.trim()) return;
        try {
            await axios.post(`${API}/agents`, { name: newName.trim(), description: newDesc.trim() }, { withCredentials: true });
            setNewName('');
            setNewDesc('');
            fetchAgents();
        } catch (e) { console.error(e); }
    };

    const handleDelete = async (id) => {
        try {
            await axios.delete(`${API}/agents/${id}`, { withCredentials: true });
            fetchAgents();
        } catch (e) { console.error(e); }
    };

    const copyKey = (key) => {
        const el = document.createElement('textarea');
        el.value = key;
        document.body.appendChild(el);
        el.select();
        document.execCommand('copy');
        document.body.removeChild(el);
        setCopiedKey(key);
        setTimeout(() => setCopiedKey(null), 2000);
    };

    return (
        <ScrollArea className="h-full" data-testid="agents-manager">
            <div className="max-w-3xl mx-auto p-6 space-y-6">
                <div>
                    <div className="flex items-center gap-2 mb-1">
                        <Bot size={16} className="text-cyan-400" />
                        <h2 className="text-sm font-heading font-semibold text-zinc-200">Agents</h2>
                    </div>
                    <p className="text-xs text-zinc-500">Create agents with isolated memory pools. Each agent gets its own API key.</p>
                </div>

                {/* Create agent */}
                <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-4 space-y-3">
                    <input
                        value={newName}
                        onChange={e => setNewName(e.target.value)}
                        placeholder="Agent name (e.g. Support Bot)"
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-md px-3 py-2 text-xs text-zinc-300 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                        data-testid="agent-name-input"
                    />
                    <input
                        value={newDesc}
                        onChange={e => setNewDesc(e.target.value)}
                        placeholder="Description (optional)"
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-md px-3 py-2 text-xs text-zinc-300 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                        data-testid="agent-desc-input"
                    />
                    <Button size="sm" onClick={handleCreate} disabled={!newName.trim()}
                        className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 text-xs px-4" data-testid="create-agent-button">
                        <Plus size={12} className="mr-1" />Create Agent
                    </Button>
                </div>

                {/* Agent list */}
                <div className="space-y-3">
                    {agents.length === 0 && (
                        <div className="text-center py-8">
                            <Bot size={24} className="text-zinc-700 mx-auto mb-2" />
                            <p className="text-xs text-zinc-600">No agents yet. Create one to get started.</p>
                        </div>
                    )}
                    {agents.map(agent => (
                        <div key={agent.id} className="bg-zinc-900/50 border border-zinc-800 rounded-md p-4" data-testid={`agent-card-${agent.id}`}>
                            <div className="flex items-start justify-between mb-3">
                                <div>
                                    <div className="flex items-center gap-2">
                                        <Bot size={14} className="text-cyan-400" />
                                        <span className="text-sm font-medium text-zinc-200">{agent.name}</span>
                                    </div>
                                    {agent.description && <p className="text-[10px] text-zinc-500 mt-0.5 ml-5">{agent.description}</p>}
                                </div>
                                <button
                                    onClick={() => handleDelete(agent.id)}
                                    className="text-zinc-600 hover:text-red-400 p-1 transition-colors"
                                    data-testid={`delete-agent-${agent.id}`}
                                >
                                    <Trash2 size={13} />
                                </button>
                            </div>

                            <div className="flex items-center gap-2 bg-zinc-950 rounded px-3 py-2 mb-2">
                                <Key size={11} className="text-zinc-600 shrink-0" />
                                <code className="text-[10px] font-mono text-zinc-400 flex-1 select-all truncate">{agent.api_key}</code>
                                <button onClick={() => copyKey(agent.api_key)} className="text-zinc-600 hover:text-zinc-300 transition-colors shrink-0"
                                    data-testid={`copy-agent-key-${agent.id}`}>
                                    {copiedKey === agent.api_key ? <Check size={11} /> : <Copy size={11} />}
                                </button>
                            </div>

                            <div className="flex items-center gap-4 text-[9px] font-mono text-zinc-600">
                                <span><Activity size={9} className="inline mr-1" />{agent.api_calls || 0} API calls</span>
                                <span>Created: {new Date(agent.created_at).toLocaleDateString()}</span>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </ScrollArea>
    );
}
