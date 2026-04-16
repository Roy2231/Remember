import { useState, useEffect, useCallback } from 'react';
import '@/App.css';
import axios from 'axios';
import ChatPanel from '@/components/ChatPanel';
import ExecutionVisualizer from '@/components/ExecutionVisualizer';
import MemoryInspector from '@/components/MemoryInspector';
import ScoreSimulator from '@/components/ScoreSimulator';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Database, Sliders, Brain } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
    const [sessions, setSessions] = useState([]);
    const [sessionId, setSessionId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [memories, setMemories] = useState([]);
    const [execution, setExecution] = useState(null);
    const [loading, setLoading] = useState(false);

    // ── Sessions ──────────────────────────────────────────
    const fetchSessions = useCallback(async () => {
        try {
            const res = await axios.get(`${API}/sessions`);
            setSessions(res.data);
        } catch (e) {
            console.error('Failed to fetch sessions:', e);
        }
    }, []);

    const createSession = useCallback(async () => {
        try {
            const res = await axios.post(`${API}/sessions`);
            setSessions(prev => [res.data, ...prev]);
            setSessionId(res.data.id);
            setMessages([]);
            setExecution(null);
            return res.data.id;
        } catch (e) {
            console.error('Failed to create session:', e);
            return null;
        }
    }, []);

    const deleteSession = useCallback(async (sid) => {
        try {
            await axios.delete(`${API}/sessions/${sid}`);
            setSessions(prev => prev.filter(s => s.id !== sid));
            if (sessionId === sid) {
                setSessionId(null);
                setMessages([]);
                setExecution(null);
            }
        } catch (e) {
            console.error('Failed to delete session:', e);
        }
    }, [sessionId]);

    const switchSession = useCallback(async (sid) => {
        setSessionId(sid);
        setExecution(null);
        try {
            const res = await axios.get(`${API}/chat/history`, { params: { session_id: sid } });
            setMessages(res.data);
        } catch (e) {
            console.error('Failed to fetch history:', e);
            setMessages([]);
        }
    }, []);

    // Boot: fetch sessions, auto-select or create first
    useEffect(() => {
        (async () => {
            try {
                const res = await axios.get(`${API}/sessions`);
                const list = res.data;
                setSessions(list);
                if (list.length > 0) {
                    const first = list[0];
                    setSessionId(first.id);
                    const hRes = await axios.get(`${API}/chat/history`, { params: { session_id: first.id } });
                    setMessages(hRes.data);
                } else {
                    const cRes = await axios.post(`${API}/sessions`);
                    setSessions([cRes.data]);
                    setSessionId(cRes.data.id);
                }
            } catch (e) {
                console.error('Boot error:', e);
            }
        })();
    }, []);

    // ── Memories ──────────────────────────────────────────
    const fetchMemories = useCallback(async () => {
        try {
            const res = await axios.get(`${API}/memories`);
            setMemories(res.data);
        } catch (e) {
            console.error('Failed to fetch memories:', e);
        }
    }, []);

    useEffect(() => { fetchMemories(); }, [fetchMemories]);

    // ── Chat ──────────────────────────────────────────────
    const handleSendMessage = useCallback(async (text) => {
        let activeSessionId = sessionId;
        if (!activeSessionId) {
            activeSessionId = await createSession();
            if (!activeSessionId) return;
        }

        const tempId = 'temp-' + Date.now();
        setMessages(prev => [...prev, {
            id: tempId, message: text, response: null, execution_id: null,
            used_memories: [], discarded_memories: [], pending: true,
        }]);
        setLoading(true);

        try {
            const res = await axios.post(`${API}/chat`, {
                message: text,
                session_id: activeSessionId,
            }, { timeout: 60000 });
            setMessages(prev => prev.map(m => m.id === tempId ? res.data : m));

            if (res.data.execution_id) {
                const execRes = await axios.get(`${API}/execution/${res.data.execution_id}`);
                setExecution(execRes.data);
            }

            fetchMemories();
            fetchSessions();
        } catch (e) {
            console.error('Chat error:', e);
            setMessages(prev => prev.map(m => m.id === tempId ? {
                ...m, response: 'Failed to get response. Please try again.', pending: false,
            } : m));
        } finally {
            setLoading(false);
        }
    }, [sessionId, createSession, fetchMemories, fetchSessions]);

    // ── Execution ─────────────────────────────────────────
    const handleViewExecution = useCallback(async (executionId) => {
        try {
            const res = await axios.get(`${API}/execution/${executionId}`);
            setExecution(res.data);
        } catch (e) {
            console.error('Failed to fetch execution:', e);
        }
    }, []);

    // ── Memory actions ────────────────────────────────────
    const handleDeleteMemory = useCallback(async (memoryId) => {
        try {
            await axios.delete(`${API}/memories/${memoryId}`);
            fetchMemories();
        } catch (e) {
            console.error('Failed to delete memory:', e);
        }
    }, [fetchMemories]);

    const handleToggleMemory = useCallback(async (memoryId) => {
        try {
            await axios.patch(`${API}/memories/${memoryId}/toggle`);
            fetchMemories();
        } catch (e) {
            console.error('Failed to toggle memory:', e);
        }
    }, [fetchMemories]);

    const handleFeedback = useCallback(async (memoryId, direction) => {
        const mem = memories.find(m => m.id === memoryId);
        if (!mem) return;
        const delta = direction === 'up' ? 0.15 : -0.15;
        const newScore = Math.min(Math.max(mem.feedback + delta, 0), 1);
        try {
            await axios.post(`${API}/memories/${memoryId}/feedback`, { score: newScore });
            fetchMemories();
        } catch (e) {
            console.error('Failed to submit feedback:', e);
        }
    }, [memories, fetchMemories]);

    return (
        <div className="h-screen w-full flex overflow-hidden bg-zinc-950 text-zinc-50" data-testid="app-root">
            {/* Left Panel — Chat */}
            <div className="w-[320px] h-full border-r border-zinc-800 flex flex-col shrink-0">
                <ChatPanel
                    messages={messages}
                    onSendMessage={handleSendMessage}
                    onViewExecution={handleViewExecution}
                    loading={loading}
                    sessionId={sessionId}
                    sessions={sessions}
                    onSwitchSession={switchSession}
                    onNewSession={createSession}
                    onDeleteSession={deleteSession}
                />
            </div>

            {/* Center Panel — Execution Visualizer */}
            <div className="flex-1 h-full flex flex-col min-w-0">
                <ExecutionVisualizer execution={execution} />
            </div>

            {/* Right Panel — Inspector + Simulator */}
            <div className="w-[340px] h-full border-l border-zinc-800 flex flex-col shrink-0">
                <Tabs defaultValue="inspector" className="flex flex-col h-full">
                    <div className="border-b border-zinc-800">
                        <TabsList className="w-full bg-transparent rounded-none h-9 p-0 gap-0">
                            <TabsTrigger
                                value="inspector"
                                className="flex-1 rounded-none text-xs data-[state=active]:bg-zinc-900 data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-blue-500"
                                data-testid="tab-inspector"
                            >
                                <Database size={12} className="mr-1.5" />
                                Inspector
                            </TabsTrigger>
                            <TabsTrigger
                                value="simulator"
                                className="flex-1 rounded-none text-xs data-[state=active]:bg-zinc-900 data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-amber-500"
                                data-testid="tab-simulator"
                            >
                                <Sliders size={12} className="mr-1.5" />
                                Simulator
                            </TabsTrigger>
                        </TabsList>
                    </div>
                    <TabsContent value="inspector" className="flex-1 mt-0 overflow-hidden">
                        <MemoryInspector
                            memories={memories}
                            onDelete={handleDeleteMemory}
                            onToggle={handleToggleMemory}
                            onFeedback={handleFeedback}
                            onRefresh={fetchMemories}
                        />
                    </TabsContent>
                    <TabsContent value="simulator" className="flex-1 mt-0 overflow-hidden">
                        <ScoreSimulator />
                    </TabsContent>
                </Tabs>

                {/* Footer branding */}
                <div className="px-3 py-2 border-t border-zinc-800 flex items-center gap-1.5">
                    <Brain size={11} className="text-zinc-700" />
                    <span className="text-[9px] font-mono text-zinc-700">AI Memory System v1.0</span>
                </div>
            </div>
        </div>
    );
}

export default App;
