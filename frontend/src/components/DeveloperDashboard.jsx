import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import {
    Users, Database, Activity, Key, Search, Copy, Plus, Trash2, Eye,
    ChevronRight, MessageSquare, Clock, ThumbsUp, ThumbsDown, Check, Shield,
    HardDrive, BarChart3, Bot, Sliders
} from 'lucide-react';
import ConnectDatabase from '@/components/ConnectDatabase';
import EvaluationDashboard from '@/components/EvaluationDashboard';
import AgentsManager from '@/components/AgentsManager';
import DashboardSimulator from '@/components/DashboardSimulator';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function StatCard({ icon: Icon, label, value, color }) {
    return (
        <div className="bg-zinc-900 border border-zinc-800 rounded-md p-4" data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}>
            <div className="flex items-center gap-2 mb-2">
                <Icon size={14} className={color} />
                <span className="text-[10px] tracking-[0.12em] uppercase font-semibold text-zinc-500">{label}</span>
            </div>
            <span className="text-2xl font-heading font-semibold text-zinc-100">{value}</span>
        </div>
    );
}

function UserListItem({ user, selected, onClick }) {
    return (
        <div
            className={`px-3 py-2.5 cursor-pointer border-b border-zinc-800/50 transition-colors ${selected ? 'bg-zinc-800/50' : 'hover:bg-zinc-800/30'}`}
            onClick={onClick}
            data-testid={`user-row-${user.user_id}`}
        >
            <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-zinc-200 truncate">{user.user_id}</span>
                <ChevronRight size={12} className="text-zinc-600 shrink-0" />
            </div>
            <div className="flex items-center gap-3 mt-1">
                <span className="text-[10px] font-mono text-zinc-500">{user.memory_count || 0} memories</span>
                <span className="text-[10px] font-mono text-zinc-600">{user.chat_count || 0} chats</span>
            </div>
        </div>
    );
}

function MemoryTimeline({ memories }) {
    if (!memories || memories.length === 0) return <p className="text-xs text-zinc-600 p-3">No memories</p>;
    return (
        <div className="space-y-1.5 p-3">
            {memories.map(mem => (
                <div key={mem.id} className="flex gap-2 group" data-testid={`user-memory-${mem.id}`}>
                    <div className="flex flex-col items-center pt-1">
                        <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${mem.active ? 'bg-emerald-400' : 'bg-zinc-600'}`} />
                        <div className="w-px flex-1 bg-zinc-800 mt-1" />
                    </div>
                    <div className="flex-1 pb-3">
                        <p className="text-xs text-zinc-300 leading-relaxed">{mem.text}</p>
                        <div className="flex items-center gap-2 mt-1">
                            <Badge variant="outline" className={`text-[9px] px-1.5 py-0 font-mono ${mem.final_score >= 0.42 ? 'border-emerald-500/30 text-emerald-400' : 'border-zinc-600 text-zinc-500'}`}>
                                {mem.final_score.toFixed(3)}
                            </Badge>
                            <span className="text-[9px] font-mono text-zinc-600">fb:{mem.feedback.toFixed(2)}</span>
                            <span className="text-[9px] font-mono text-zinc-700">{mem.usage_count}x</span>
                        </div>
                    </div>
                </div>
            ))}
        </div>
    );
}

function ChatHistory({ chats }) {
    if (!chats || chats.length === 0) return <p className="text-xs text-zinc-600 p-3">No chat history</p>;
    return (
        <div className="space-y-3 p-3">
            {chats.map(c => (
                <div key={c.id} className="space-y-1.5" data-testid={`user-chat-${c.id}`}>
                    <div className="flex justify-end">
                        <div className="bg-zinc-800 text-zinc-200 text-xs px-2.5 py-1.5 rounded-md max-w-[80%]">{c.message}</div>
                    </div>
                    <div className="border-l-2 border-zinc-700 pl-2.5">
                        <p className="text-xs text-zinc-400 leading-relaxed">{c.response}</p>
                        {c.used_memories && c.used_memories.length > 0 && (
                            <Badge className="text-[9px] px-1 py-0 mt-1 border-blue-500/30 bg-blue-500/10 text-blue-400" variant="outline">
                                {c.used_memories.length} memories
                            </Badge>
                        )}
                    </div>
                    <p className="text-[9px] font-mono text-zinc-700">{new Date(c.timestamp).toLocaleString()}</p>
                </div>
            ))}
        </div>
    );
}

function ExecutionList({ executions }) {
    if (!executions || executions.length === 0) return <p className="text-xs text-zinc-600 p-3">No executions</p>;
    return (
        <div className="space-y-2 p-3">
            {executions.map(ex => (
                <div key={ex.id} className="bg-zinc-900/50 border border-zinc-800 rounded-md p-2.5" data-testid={`user-exec-${ex.id}`}>
                    <div className="flex items-center justify-between mb-1.5">
                        <span className="text-[10px] font-mono text-zinc-400">{ex.id.slice(0, 12)}...</span>
                        <span className="text-[10px] font-mono text-zinc-600">{Math.round(ex.total_duration_ms)}ms</span>
                    </div>
                    <div className="flex items-center gap-1 flex-wrap">
                        {ex.nodes.map(n => (
                            <Badge key={n.id} variant="outline" className="text-[8px] px-1 py-0 border-zinc-700 text-zinc-500">
                                {n.label}
                            </Badge>
                        ))}
                    </div>
                    <p className="text-[9px] font-mono text-zinc-700 mt-1">{new Date(ex.timestamp).toLocaleString()}</p>
                </div>
            ))}
        </div>
    );
}

function ApiKeyManager() {
    const [keys, setKeys] = useState([]);
    const [newKeyName, setNewKeyName] = useState('');
    const [createdKey, setCreatedKey] = useState(null);
    const [copied, setCopied] = useState(false);

    const fetchKeys = useCallback(async () => {
        try { const res = await axios.get(`${API}/dashboard/api-keys`); setKeys(res.data); } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { fetchKeys(); }, [fetchKeys]);

    const handleCreate = async () => {
        if (!newKeyName.trim()) return;
        try {
            const res = await axios.post(`${API}/dashboard/api-keys`, { name: newKeyName.trim() });
            setCreatedKey(res.data.key);
            setNewKeyName('');
            fetchKeys();
        } catch (e) { console.error(e); }
    };

    const handleRevoke = async (keyId) => {
        try { await axios.delete(`${API}/dashboard/api-keys/${keyId}`); fetchKeys(); } catch (e) { console.error(e); }
    };

    const copyKey = () => {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(createdKey).catch(() => {
                const el = document.createElement('textarea');
                el.value = createdKey;
                document.body.appendChild(el);
                el.select();
                document.execCommand('copy');
                document.body.removeChild(el);
            });
        } else {
            const el = document.createElement('textarea');
            el.value = createdKey;
            document.body.appendChild(el);
            el.select();
            document.execCommand('copy');
            document.body.removeChild(el);
        }
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className="space-y-4" data-testid="api-key-manager">
            {/* Create key */}
            <div className="flex gap-2">
                <input
                    value={newKeyName}
                    onChange={e => setNewKeyName(e.target.value)}
                    placeholder="Key name (e.g. Production)"
                    className="flex-1 bg-zinc-900 border border-zinc-800 rounded-md px-3 py-1.5 text-xs text-zinc-300 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                    data-testid="api-key-name-input"
                    onKeyDown={e => e.key === 'Enter' && handleCreate()}
                />
                <Button size="sm" onClick={handleCreate} disabled={!newKeyName.trim()}
                    className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 text-xs px-3" data-testid="create-api-key-button">
                    <Plus size={12} className="mr-1" />Create
                </Button>
            </div>

            {/* Newly created key */}
            {createdKey && (
                <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-md p-3" data-testid="new-api-key-display">
                    <p className="text-[10px] text-emerald-400 font-semibold mb-1">API Key Created (copy now, shown once):</p>
                    <div className="flex items-center gap-2">
                        <code className="flex-1 text-xs font-mono text-emerald-300 bg-zinc-950 px-2 py-1 rounded select-all break-all">{createdKey}</code>
                        <button onClick={copyKey} className="text-emerald-400 hover:text-emerald-300 p-1" data-testid="copy-api-key-button">
                            {copied ? <Check size={14} /> : <Copy size={14} />}
                        </button>
                    </div>
                </div>
            )}

            {/* Integration snippet */}
            <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-3">
                <p className="text-[10px] tracking-[0.12em] uppercase font-semibold text-zinc-500 mb-2">Integration</p>
                <pre className="text-[10px] font-mono text-zinc-400 leading-relaxed whitespace-pre-wrap">{`# Store memories for a user
curl -X POST ${BACKEND_URL}/api/v1/memories \\
  -H "X-API-Key: YOUR_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"user_id":"user_123","memories":["likes coffee"]}'

# Chat with memory pipeline
curl -X POST ${BACKEND_URL}/api/v1/chat \\
  -H "X-API-Key: YOUR_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"user_id":"user_123","message":"Hello!"}'`}</pre>
            </div>

            {/* Key list */}
            <div className="space-y-1.5">
                {keys.map(k => (
                    <div key={k.id} className="flex items-center justify-between bg-zinc-900/50 border border-zinc-800 rounded-md px-3 py-2" data-testid={`api-key-item-${k.id}`}>
                        <div className="min-w-0">
                            <div className="flex items-center gap-2">
                                <Key size={11} className="text-zinc-500 shrink-0" />
                                <span className="text-xs text-zinc-300 font-medium">{k.name}</span>
                                <Badge variant="outline" className={`text-[8px] px-1 py-0 ${k.active ? 'border-emerald-500/30 text-emerald-400' : 'border-red-500/30 text-red-400'}`}>
                                    {k.active ? 'active' : 'revoked'}
                                </Badge>
                            </div>
                            <div className="flex items-center gap-3 mt-0.5">
                                <code className="text-[10px] font-mono text-zinc-600">{k.key_preview}</code>
                                <span className="text-[9px] font-mono text-zinc-700">{k.usage_count || 0} calls</span>
                            </div>
                        </div>
                        {k.active && (
                            <button onClick={() => handleRevoke(k.id)} className="text-zinc-600 hover:text-red-400 p-1 transition-colors" data-testid={`revoke-key-${k.id}`}>
                                <Trash2 size={12} />
                            </button>
                        )}
                    </div>
                ))}
                {keys.length === 0 && <p className="text-xs text-zinc-600 text-center py-2">No API keys yet</p>}
            </div>
        </div>
    );
}

export default function DeveloperDashboard() {
    const [stats, setStats] = useState(null);
    const [users, setUsers] = useState([]);
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedUserId, setSelectedUserId] = useState(null);
    const [userDetail, setUserDetail] = useState(null);
    const [activeTab, setActiveTab] = useState('users');

    const fetchStats = useCallback(async () => {
        try { const res = await axios.get(`${API}/dashboard/stats`); setStats(res.data); } catch (e) { console.error(e); }
    }, []);

    const fetchUsers = useCallback(async (q) => {
        try { const res = await axios.get(`${API}/dashboard/users`, { params: q ? { search: q } : {} }); setUsers(res.data); } catch (e) { console.error(e); }
    }, []);

    const fetchUserDetail = useCallback(async (uid) => {
        try { const res = await axios.get(`${API}/dashboard/users/${uid}`); setUserDetail(res.data); } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { fetchStats(); fetchUsers(); }, [fetchStats, fetchUsers]);

    useEffect(() => {
        if (selectedUserId) fetchUserDetail(selectedUserId);
        else setUserDetail(null);
    }, [selectedUserId, fetchUserDetail]);

    const handleSearch = (val) => {
        setSearchQuery(val);
        fetchUsers(val || undefined);
    };

    return (
        <div className="flex-1 h-full flex flex-col overflow-hidden" data-testid="developer-dashboard">
            {/* Stats Row */}
            <div className="p-4 pb-0 border-b border-zinc-800">
                <div className="flex items-center gap-2 mb-3">
                    <Shield size={16} className="text-yellow-400" />
                    <h1 className="text-lg font-heading font-medium text-zinc-100">Developer Dashboard</h1>
                </div>
                {stats ? (
                    <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3 mb-4">
                        <StatCard icon={Users} label="Users" value={stats.total_users} color="text-blue-400" />
                        <StatCard icon={Database} label="Memories" value={stats.total_memories} color="text-emerald-400" />
                        <StatCard icon={MessageSquare} label="Chats" value={stats.total_chats} color="text-violet-400" />
                        <StatCard icon={Activity} label="Executions" value={stats.total_executions} color="text-amber-400" />
                        <StatCard icon={Key} label="API Keys" value={stats.total_api_keys} color="text-cyan-400" />
                        <StatCard icon={Activity} label="API Calls" value={stats.total_api_calls} color="text-rose-400" />
                        <StatCard icon={Clock} label="Sessions" value={stats.total_sessions} color="text-zinc-400" />
                    </div>
                ) : (
                    <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3 mb-4">
                        {Array.from({length: 7}).map((_, i) => (
                            <div key={i} className="bg-zinc-900 border border-zinc-800 rounded-sm p-4 animate-pulse">
                                <div className="h-3 w-16 bg-zinc-800 rounded-sm mb-2" />
                                <div className="h-6 w-10 bg-zinc-800 rounded-sm" />
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Main Content: Tabs for Users / API Keys */}
            <div className="flex-1 flex flex-col overflow-hidden">
                <Tabs value={activeTab} onValueChange={setActiveTab} className="flex flex-col h-full">
                    <div className="border-b border-zinc-800 px-4">
                        <TabsList className="bg-transparent rounded-none h-9 p-0 gap-0">
                            <TabsTrigger value="users" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-blue-500 px-4"
                                data-testid="dashboard-tab-users">
                                <Users size={12} className="mr-1.5" />Users
                            </TabsTrigger>
                            <TabsTrigger value="api-keys" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-amber-500 px-4"
                                data-testid="dashboard-tab-api-keys">
                                <Key size={12} className="mr-1.5" />API Keys
                            </TabsTrigger>
                            <TabsTrigger value="connect-db" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-emerald-500 px-4"
                                data-testid="dashboard-tab-connect-db">
                                <HardDrive size={12} className="mr-1.5" />Connect DB
                            </TabsTrigger>
                            <TabsTrigger value="evaluation" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-violet-500 px-4"
                                data-testid="dashboard-tab-evaluation">
                                <BarChart3 size={12} className="mr-1.5" />Evaluation
                            </TabsTrigger>
                            <TabsTrigger value="agents" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-cyan-500 px-4"
                                data-testid="dashboard-tab-agents">
                                <Bot size={12} className="mr-1.5" />Agents
                            </TabsTrigger>
                            <TabsTrigger value="simulator" className="rounded-none text-xs data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-yellow-500 px-4"
                                data-testid="dashboard-tab-simulator">
                                <Sliders size={12} className="mr-1.5" />Simulator
                            </TabsTrigger>
                        </TabsList>
                    </div>

                    <TabsContent value="users" className="flex-1 mt-0 overflow-hidden">
                        <div className="flex h-full">
                            {/* User List */}
                            <div className="w-[300px] h-full border-r border-zinc-800 flex flex-col shrink-0">
                                <div className="p-3 border-b border-zinc-800">
                                    <div className="relative">
                                        <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-zinc-600" />
                                        <input
                                            value={searchQuery}
                                            onChange={e => handleSearch(e.target.value)}
                                            placeholder="Search users..."
                                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-7 pr-3 py-1.5 text-xs text-zinc-300 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                                            data-testid="user-search-input"
                                        />
                                    </div>
                                </div>
                                <ScrollArea className="flex-1">
                                    {users.length === 0 ? (
                                        <div className="p-6 text-center">
                                            <Users size={20} className="text-zinc-700 mx-auto mb-2" />
                                            <p className="text-xs text-zinc-600">No users yet</p>
                                            <p className="text-[10px] text-zinc-700 mt-1">Use the API to send user data</p>
                                        </div>
                                    ) : users.map(u => (
                                        <UserListItem key={u.user_id} user={u} selected={selectedUserId === u.user_id}
                                            onClick={() => setSelectedUserId(u.user_id)} />
                                    ))}
                                </ScrollArea>
                            </div>

                            {/* User Detail */}
                            <div className="flex-1 h-full flex flex-col overflow-hidden">
                                {!selectedUserId ? (
                                    <div className="flex-1 flex items-center justify-center">
                                        <div className="text-center">
                                            <Eye size={24} className="text-zinc-700 mx-auto mb-2" />
                                            <p className="text-sm text-zinc-600">Select a user to view details</p>
                                        </div>
                                    </div>
                                ) : !userDetail ? (
                                    <div className="flex-1 flex items-center justify-center">
                                        <p className="text-xs text-zinc-500">Loading...</p>
                                    </div>
                                ) : (
                                    <div className="flex-1 flex flex-col overflow-hidden">
                                        {/* User header */}
                                        <div className="px-4 py-3 border-b border-zinc-800">
                                            <div className="flex items-center gap-2">
                                                <div className="w-8 h-8 rounded-md bg-blue-500/10 border border-blue-500/20 flex items-center justify-center">
                                                    <Users size={14} className="text-blue-400" />
                                                </div>
                                                <div>
                                                    <h2 className="text-sm font-semibold text-zinc-200 font-heading">{userDetail.user.user_id}</h2>
                                                    <div className="flex items-center gap-3 mt-0.5">
                                                        <span className="text-[10px] font-mono text-zinc-500">{userDetail.memories.length} memories</span>
                                                        <span className="text-[10px] font-mono text-zinc-500">{userDetail.chats.length} chats</span>
                                                        <span className="text-[10px] font-mono text-zinc-600">since {new Date(userDetail.user.first_seen).toLocaleDateString()}</span>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>

                                        {/* Detail tabs */}
                                        <Tabs defaultValue="memories" className="flex flex-col flex-1 overflow-hidden">
                                            <div className="border-b border-zinc-800 px-4">
                                                <TabsList className="bg-transparent rounded-none h-8 p-0 gap-0">
                                                    <TabsTrigger value="memories" className="rounded-none text-[11px] data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 border-b border-transparent data-[state=active]:border-emerald-500 px-3" data-testid="user-tab-memories">
                                                        Memories ({userDetail.memories.length})
                                                    </TabsTrigger>
                                                    <TabsTrigger value="chats" className="rounded-none text-[11px] data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 border-b border-transparent data-[state=active]:border-violet-500 px-3" data-testid="user-tab-chats">
                                                        Chats ({userDetail.chats.length})
                                                    </TabsTrigger>
                                                    <TabsTrigger value="executions" className="rounded-none text-[11px] data-[state=active]:bg-transparent data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 border-b border-transparent data-[state=active]:border-amber-500 px-3" data-testid="user-tab-executions">
                                                        Traces ({userDetail.executions.length})
                                                    </TabsTrigger>
                                                </TabsList>
                                            </div>
                                            <TabsContent value="memories" className="flex-1 mt-0 overflow-hidden">
                                                <ScrollArea className="h-full"><MemoryTimeline memories={userDetail.memories} /></ScrollArea>
                                            </TabsContent>
                                            <TabsContent value="chats" className="flex-1 mt-0 overflow-hidden">
                                                <ScrollArea className="h-full"><ChatHistory chats={userDetail.chats} /></ScrollArea>
                                            </TabsContent>
                                            <TabsContent value="executions" className="flex-1 mt-0 overflow-hidden">
                                                <ScrollArea className="h-full"><ExecutionList executions={userDetail.executions} /></ScrollArea>
                                            </TabsContent>
                                        </Tabs>
                                    </div>
                                )}
                            </div>
                        </div>
                    </TabsContent>

                    <TabsContent value="api-keys" className="flex-1 mt-0 overflow-hidden">
                        <ScrollArea className="h-full">
                            <div className="max-w-2xl mx-auto p-6">
                                <ApiKeyManager />
                            </div>
                        </ScrollArea>
                    </TabsContent>

                    <TabsContent value="connect-db" className="flex-1 mt-0 overflow-hidden">
                        <ConnectDatabase />
                    </TabsContent>

                    <TabsContent value="evaluation" className="flex-1 mt-0 overflow-hidden">
                        <EvaluationDashboard />
                    </TabsContent>

                    <TabsContent value="agents" className="flex-1 mt-0 overflow-hidden">
                        <AgentsManager />
                    </TabsContent>

                    <TabsContent value="simulator" className="flex-1 mt-0 overflow-hidden">
                        <DashboardSimulator />
                    </TabsContent>
                </Tabs>
            </div>
        </div>
    );
}
