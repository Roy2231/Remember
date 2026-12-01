import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Bot, Plus, Trash2, Key, Copy, Check, Activity, ChevronRight, Database, Users, Cpu } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CATEGORIES = [
    { id: 'sales', label: 'Sales', desc: 'High recency weight for deal context' },
    { id: 'customer_chatbot', label: 'Customer Chatbot', desc: 'High feedback weight for quality' },
    { id: 'education', label: 'Education', desc: 'High frequency weight for learning patterns' },
    { id: 'research', label: 'Research', desc: 'High relevance weight for accuracy' },
    { id: 'general', label: 'General', desc: 'Balanced scoring weights' },
];

const CATEGORY_COLORS = {
    sales: 'text-yellow-400 border-yellow-400/30',
    customer_chatbot: 'text-green-400 border-green-400/30',
    education: 'text-blue-400 border-blue-400/30',
    research: 'text-violet-400 border-violet-400/30',
    general: 'text-zinc-400 border-zinc-600',
};

export default function AgentsManager() {
    const [agents, setAgents] = useState([]);
    const [newName, setNewName] = useState('');
    const [newDesc, setNewDesc] = useState('');
    const [newCategory, setNewCategory] = useState('general');
    // Models come from the server, which only lists what its configured LLM providers can run.
    const [models, setModels] = useState([]);
    const [newModel, setNewModel] = useState('');
    const [customCategory, setCustomCategory] = useState('');
    const [copiedKey, setCopiedKey] = useState(null);
    const [selectedAgent, setSelectedAgent] = useState(null);
    const [agentDetail, setAgentDetail] = useState(null);

    const fetchAgents = useCallback(async () => {
        try { const res = await axios.get(`${API}/agents`); setAgents(res.data); } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { fetchAgents(); }, [fetchAgents]);

    useEffect(() => {
        axios.get(`${API}/models`).then(res => {
            setModels(res.data);
            const preferred = res.data.find(m => m.default) || res.data[0];
            setNewModel(current => current || (preferred ? preferred.id : ''));
        }).catch(e => console.error(e));
    }, []);

    const fetchAgentDetail = useCallback(async (id) => {
        try { const res = await axios.get(`${API}/agents/${id}`); setAgentDetail(res.data); } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { if (selectedAgent) fetchAgentDetail(selectedAgent); else setAgentDetail(null); }, [selectedAgent, fetchAgentDetail]);

    const handleCreate = async () => {
        if (!newName.trim()) return;
        const category = newCategory === 'custom' && customCategory.trim() ? customCategory.trim().toLowerCase().replace(/\s+/g, '_') : newCategory;
        try {
            await axios.post(`${API}/agents`, { name: newName.trim(), description: newDesc.trim(), category, extractor_model: newModel || undefined });
            setNewName(''); setNewDesc(''); setNewCategory('general'); setCustomCategory('');
            fetchAgents();
        } catch (e) { console.error(e); }
    };

    const handleDelete = async (id) => {
        try { await axios.delete(`${API}/agents/${id}`); fetchAgents(); if (selectedAgent === id) { setSelectedAgent(null); } } catch (e) { console.error(e); }
    };

    const copyKey = (key) => {
        const el = document.createElement('textarea'); el.value = key; document.body.appendChild(el); el.select(); document.execCommand('copy'); document.body.removeChild(el);
        setCopiedKey(key); setTimeout(() => setCopiedKey(null), 2000);
    };

    return (
        <div className="flex h-full" data-testid="agents-manager">
            {/* Left: Agent list */}
            <div className="w-[340px] h-full border-r border-zinc-800 flex flex-col shrink-0">
                <div className="p-4 border-b border-zinc-800">
                    <p className="text-xs font-mono uppercase tracking-[0.2em] text-zinc-500 mb-3">Create Agent</p>
                    <input value={newName} onChange={e => setNewName(e.target.value)} placeholder="Agent name"
                        className="w-full bg-black border border-zinc-800 px-3 py-2 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-yellow-400 rounded-sm mb-2"
                        data-testid="agent-name-input" />
                    <input value={newDesc} onChange={e => setNewDesc(e.target.value)} placeholder="Description"
                        className="w-full bg-black border border-zinc-800 px-3 py-2 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-yellow-400 rounded-sm mb-2"
                        data-testid="agent-desc-input" />
                    <div className="flex flex-wrap gap-1 mb-2">
                        {CATEGORIES.map(c => (
                            <button key={c.id} onClick={() => setNewCategory(c.id)}
                                className={`text-[10px] px-2 py-1 border rounded-sm font-mono transition-colors ${newCategory === c.id ? 'border-yellow-400 text-yellow-400 bg-yellow-400/10' : 'border-zinc-800 text-zinc-500 hover:border-zinc-600'}`}
                                data-testid={`category-${c.id}`}>
                                {c.label}
                            </button>
                        ))}
                        <button onClick={() => setNewCategory('custom')}
                            className={`text-[10px] px-2 py-1 border rounded-sm font-mono transition-colors ${newCategory === 'custom' ? 'border-yellow-400 text-yellow-400 bg-yellow-400/10' : 'border-zinc-800 text-zinc-500 hover:border-zinc-600'}`}
                            data-testid="category-custom">
                            + Custom
                        </button>
                    </div>
                    {newCategory === 'custom' && (
                        <input value={customCategory} onChange={e => setCustomCategory(e.target.value)} placeholder="Custom category name"
                            className="w-full bg-black border border-zinc-800 px-3 py-2 text-xs text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-yellow-400 rounded-sm mb-2"
                            data-testid="custom-category-input" />
                    )}
                    {/* Extractor Model */}
                    <p className="text-[8px] font-mono uppercase tracking-[0.15em] text-zinc-600 mt-2 mb-1">Extractor Model</p>
                    <div className="flex flex-wrap gap-1 mb-3">
                        {models.length === 0 && <span className="text-[10px] text-zinc-600">No LLM provider configured on the server</span>}
                        {models.map(m => (
                            <button key={m.id} onClick={() => setNewModel(m.id)}
                                className={`text-[10px] px-2 py-1 border rounded-sm font-mono transition-colors flex items-center gap-1 ${newModel === m.id ? 'border-yellow-400 text-yellow-400 bg-yellow-400/10' : 'border-zinc-800 text-zinc-500 hover:border-zinc-600'}`}
                                data-testid={`model-${m.id}`}>
                                {m.label}
                                {m.default && <span className="text-[7px] px-1 py-0 rounded-sm bg-zinc-800 text-zinc-600">Default</span>}
                            </button>
                        ))}
                    </div>
                    <Button size="sm" onClick={handleCreate} disabled={!newName.trim()}
                        className="bg-yellow-400 text-black hover:bg-yellow-500 text-xs px-4 rounded-sm w-full" data-testid="create-agent-button">
                        <Plus size={12} className="mr-1" />Create Agent
                    </Button>
                </div>

                <ScrollArea className="flex-1">
                    {agents.length === 0 ? (
                        <div className="p-6 text-center"><p className="text-xs text-zinc-600">No agents yet</p></div>
                    ) : agents.map(a => (
                        <div key={a.id}
                            className={`p-3 border-b border-zinc-800/50 cursor-pointer transition-colors ${selectedAgent === a.id ? 'bg-zinc-900' : 'hover:bg-zinc-950'}`}
                            onClick={() => setSelectedAgent(a.id)}
                            data-testid={`agent-card-${a.id}`}>
                            <div className="flex items-center justify-between">
                                <span className="text-xs font-medium text-zinc-200">{a.name}</span>
                                <ChevronRight size={12} className="text-zinc-600" />
                            </div>
                            <div className="flex items-center gap-2 mt-1">
                                <Badge variant="outline" className={`text-[8px] px-1 py-0 rounded-sm font-mono ${CATEGORY_COLORS[a.category] || CATEGORY_COLORS.general}`}>
                                    {a.category || 'general'}
                                </Badge>
                                <span className="text-[9px] font-mono text-zinc-600">{a.api_calls || 0} calls</span>
                            </div>
                        </div>
                    ))}
                </ScrollArea>
            </div>

            {/* Right: Agent detail */}
            <div className="flex-1 h-full overflow-hidden">
                {!selectedAgent ? (
                    <div className="flex-1 h-full flex items-center justify-center">
                        <div className="text-center">
                            <Bot size={24} className="text-zinc-800 mx-auto mb-2" />
                            <p className="text-sm text-zinc-600">Select an agent to view details</p>
                        </div>
                    </div>
                ) : !agentDetail ? (
                    <div className="flex-1 h-full flex items-center justify-center"><p className="text-xs text-zinc-500">Loading...</p></div>
                ) : (
                    <ScrollArea className="h-full">
                        <div className="p-6 space-y-6">
                            {/* Header */}
                            <div className="flex items-start justify-between">
                                <div>
                                    <h2 className="text-lg font-heading font-medium text-zinc-100">{agentDetail.name}</h2>
                                    {agentDetail.description && <p className="text-xs text-zinc-500 mt-0.5">{agentDetail.description}</p>}
                                    <Badge variant="outline" className={`text-[9px] px-1.5 py-0 rounded-sm font-mono mt-2 ${CATEGORY_COLORS[agentDetail.category] || CATEGORY_COLORS.general}`}>
                                        {agentDetail.category || 'general'}
                                    </Badge>
                                </div>
                                <button onClick={() => handleDelete(agentDetail.id)} className="text-zinc-600 hover:text-red-400 p-1 transition-colors" data-testid={`delete-agent-${agentDetail.id}`}>
                                    <Trash2 size={14} />
                                </button>
                            </div>

                            {/* Stats grid */}
                            <div className="grid grid-cols-4 gap-px bg-zinc-800">
                                {[
                                    { label: 'MEMORIES', value: agentDetail.memory_count || 0, icon: Database },
                                    { label: 'USERS', value: agentDetail.user_count || 0, icon: Users },
                                    { label: 'AVG SCORE', value: agentDetail.avg_score?.toFixed(3) || '0', icon: Activity },
                                    { label: 'ACTIVE', value: agentDetail.active_memories || 0, icon: Bot },
                                ].map(s => (
                                    <div key={s.label} className="bg-zinc-950 p-3">
                                        <div className="flex items-center gap-1 mb-1">
                                            <s.icon size={10} className="text-zinc-600" />
                                            <span className="text-[8px] font-mono uppercase tracking-[0.15em] text-zinc-600">{s.label}</span>
                                        </div>
                                        <span className="text-lg font-heading font-medium text-zinc-100">{s.value}</span>
                                    </div>
                                ))}
                            </div>

                            {/* Extractor Model */}
                            <div>
                                <p className="text-[8px] font-mono uppercase tracking-[0.15em] text-zinc-600 mb-2">Extractor Model</p>
                                <div className="flex items-center gap-2 bg-zinc-950 border border-zinc-800 px-3 py-2">
                                    <Cpu size={11} className="text-yellow-400 shrink-0" />
                                    <span className="text-xs font-mono text-zinc-300">{agentDetail.extractor_model || 'default'}</span>
                                    <Badge variant="outline" className="text-[7px] px-1 py-0 rounded-sm border-yellow-400/30 text-yellow-400 ml-auto">SOTA</Badge>
                                </div>
                            </div>

                            {/* API Key */}
                            <div>
                                <p className="text-[8px] font-mono uppercase tracking-[0.15em] text-zinc-600 mb-2">API Key</p>
                                <div className="flex items-center gap-2 bg-black border border-zinc-800 px-3 py-2">
                                    <Key size={11} className="text-zinc-600 shrink-0" />
                                    <code className="text-[10px] font-mono text-zinc-400 flex-1 select-all truncate">{agentDetail.api_key}</code>
                                    <button onClick={() => copyKey(agentDetail.api_key)} className="text-zinc-600 hover:text-yellow-400 transition-colors shrink-0"
                                        data-testid={`copy-agent-key-${agentDetail.id}`}>
                                        {copiedKey === agentDetail.api_key ? <Check size={11} className="text-green-400" /> : <Copy size={11} />}
                                    </button>
                                </div>
                            </div>

                            {/* Scoring Weights */}
                            {agentDetail.scoring_weights && (
                                <div>
                                    <p className="text-[8px] font-mono uppercase tracking-[0.15em] text-zinc-600 mb-2">Scoring Weights</p>
                                    <div className="grid grid-cols-2 gap-2">
                                        {Object.entries(agentDetail.scoring_weights).map(([k, v]) => (
                                            <div key={k} className="flex items-center justify-between bg-zinc-950 border border-zinc-800 px-3 py-2">
                                                <span className="text-[10px] font-mono text-zinc-500">{k.replace('_weight', '')}</span>
                                                <span className="text-xs font-mono font-medium text-zinc-200">{(v * 100).toFixed(0)}%</span>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    </ScrollArea>
                )}
            </div>
        </div>
    );
}
