import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import ChatPanel from '@/components/ChatPanel';
import ExecutionVisualizer from '@/components/ExecutionVisualizer';
import MemoryInspector from '@/components/MemoryInspector';
import ScoreSimulator from '@/components/ScoreSimulator';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Database, Sliders, Brain } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function ChatView() {
    const [sessions, setSessions] = useState([]);
    const [sessionId, setSessionId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [memories, setMemories] = useState([]);
    const [execution, setExecution] = useState(null);
    const [loading, setLoading] = useState(false);

    const fetchSessions = useCallback(async () => {
        try { const res = await axios.get(`${API}/sessions`); setSessions(res.data); } catch (e) { console.error(e); }
    }, []);

    const createSession = useCallback(async () => {
        try {
            const res = await axios.post(`${API}/sessions`);
            setSessions(prev => [res.data, ...prev]);
            setSessionId(res.data.id);
            setMessages([]);
            setExecution(null);
            return res.data.id;
        } catch (e) { console.error(e); return null; }
    }, []);

    const deleteSession = useCallback(async (sid) => {
        try {
            await axios.delete(`${API}/sessions/${sid}`);
            setSessions(prev => prev.filter(s => s.id !== sid));
            if (sessionId === sid) { setSessionId(null); setMessages([]); setExecution(null); }
        } catch (e) { console.error(e); }
    }, [sessionId]);

    const switchSession = useCallback(async (sid) => {
        setSessionId(sid);
        setExecution(null);
        try { const res = await axios.get(`${API}/chat/history`, { params: { session_id: sid } }); setMessages(res.data); }
        catch (e) { setMessages([]); }
    }, []);

    useEffect(() => {
        (async () => {
            try {
                const res = await axios.get(`${API}/sessions`);
                setSessions(res.data);
                if (res.data.length > 0) {
                    setSessionId(res.data[0].id);
                    const h = await axios.get(`${API}/chat/history`, { params: { session_id: res.data[0].id } });
                    setMessages(h.data);
                } else {
                    const c = await axios.post(`${API}/sessions`);
                    setSessions([c.data]);
                    setSessionId(c.data.id);
                }
            } catch (e) { console.error(e); }
        })();
    }, []);

    const fetchMemories = useCallback(async () => {
        try {
            const params = sessionId ? { session_id: sessionId } : {};
            const res = await axios.get(`${API}/memories`, { params });
            setMemories(res.data);
        } catch (e) { console.error(e); }
    }, [sessionId]);

    useEffect(() => { fetchMemories(); }, [fetchMemories]);

    const handleSendMessage = useCallback(async (text) => {
        let sid = sessionId;
        if (!sid) { sid = await createSession(); if (!sid) return; }
        const tempId = 'temp-' + Date.now();
        setMessages(prev => [...prev, { id: tempId, message: text, response: null, pending: true, used_memories: [], discarded_memories: [] }]);
        setLoading(true);
        try {
            const res = await axios.post(`${API}/chat`, { message: text, session_id: sid }, { timeout: 60000 });
            setMessages(prev => prev.map(m => m.id === tempId ? res.data : m));
            if (res.data.execution_id) {
                const exec = await axios.get(`${API}/execution/${res.data.execution_id}`);
                setExecution(exec.data);
            }
            fetchMemories();
            fetchSessions();
        } catch (e) {
            setMessages(prev => prev.map(m => m.id === tempId ? { ...m, response: 'Failed. Try again.', pending: false } : m));
        } finally { setLoading(false); }
    }, [sessionId, createSession, fetchMemories, fetchSessions]);

    const handleViewExecution = useCallback(async (eid) => {
        try { const res = await axios.get(`${API}/execution/${eid}`); setExecution(res.data); } catch (e) { console.error(e); }
    }, []);

    const handleDeleteMemory = useCallback(async (mid) => {
        try { await axios.delete(`${API}/memories/${mid}`); fetchMemories(); } catch (e) { console.error(e); }
    }, [fetchMemories]);

    const handleToggleMemory = useCallback(async (mid) => {
        try { await axios.patch(`${API}/memories/${mid}/toggle`); fetchMemories(); } catch (e) { console.error(e); }
    }, [fetchMemories]);

    const handleFeedback = useCallback(async (mid, dir) => {
        const mem = memories.find(m => m.id === mid);
        if (!mem) return;
        const newScore = Math.min(Math.max(mem.feedback + (dir === 'up' ? 0.15 : -0.15), 0), 1);
        try { await axios.post(`${API}/memories/${mid}/feedback`, { score: newScore }); fetchMemories(); } catch (e) { console.error(e); }
    }, [memories, fetchMemories]);

    return (
        <div className="flex-1 h-full flex overflow-hidden">
            <div className="w-[320px] h-full border-r border-zinc-800 flex flex-col shrink-0">
                <ChatPanel messages={messages} onSendMessage={handleSendMessage} onViewExecution={handleViewExecution}
                    loading={loading} sessionId={sessionId} sessions={sessions}
                    onSwitchSession={switchSession} onNewSession={createSession} onDeleteSession={deleteSession} />
            </div>
            <div className="flex-1 h-full flex flex-col min-w-0">
                <ExecutionVisualizer execution={execution} />
            </div>
            <div className="w-[340px] h-full border-l border-zinc-800 flex flex-col shrink-0">
                <Tabs defaultValue="inspector" className="flex flex-col h-full">
                    <div className="border-b border-zinc-800">
                        <TabsList className="w-full bg-transparent rounded-none h-9 p-0 gap-0">
                            <TabsTrigger value="inspector" className="flex-1 rounded-none text-xs data-[state=active]:bg-zinc-900 data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-blue-500" data-testid="tab-inspector">
                                <Database size={12} className="mr-1.5" />Inspector
                            </TabsTrigger>
                            <TabsTrigger value="simulator" className="flex-1 rounded-none text-xs data-[state=active]:bg-zinc-900 data-[state=active]:text-zinc-200 data-[state=active]:shadow-none text-zinc-500 hover:text-zinc-400 border-b-2 border-transparent data-[state=active]:border-amber-500" data-testid="tab-simulator">
                                <Sliders size={12} className="mr-1.5" />Simulator
                            </TabsTrigger>
                        </TabsList>
                    </div>
                    <TabsContent value="inspector" className="flex-1 mt-0 overflow-hidden">
                        <MemoryInspector memories={memories} onDelete={handleDeleteMemory} onToggle={handleToggleMemory} onFeedback={handleFeedback} onRefresh={fetchMemories} />
                    </TabsContent>
                    <TabsContent value="simulator" className="flex-1 mt-0 overflow-hidden">
                        <ScoreSimulator />
                    </TabsContent>
                </Tabs>
                <div className="px-3 py-2 border-t border-zinc-800 flex items-center gap-1.5">
                    <Brain size={11} className="text-zinc-700" />
                    <span className="text-[9px] font-mono text-zinc-700">remember — playground</span>
                </div>
            </div>
        </div>
    );
}
