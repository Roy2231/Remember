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

function generateSessionId() {
    return 'sess-' + Math.random().toString(36).substring(2, 10);
}

function App() {
    const [sessionId] = useState(() => generateSessionId());
    const [messages, setMessages] = useState([]);
    const [memories, setMemories] = useState([]);
    const [execution, setExecution] = useState(null);
    const [loading, setLoading] = useState(false);

    const fetchMemories = useCallback(async () => {
        try {
            const res = await axios.get(`${API}/memories`);
            setMemories(res.data);
        } catch (e) {
            console.error('Failed to fetch memories:', e);
        }
    }, []);

    const fetchHistory = useCallback(async () => {
        try {
            const res = await axios.get(`${API}/chat/history`, { params: { session_id: sessionId } });
            setMessages(res.data);
        } catch (e) {
            console.error('Failed to fetch history:', e);
        }
    }, [sessionId]);

    useEffect(() => {
        fetchMemories();
        fetchHistory();
    }, [fetchMemories, fetchHistory]);

    const handleSendMessage = useCallback(async (text) => {
        const tempId = 'temp-' + Date.now();
        // Optimistic: show user message immediately
        setMessages(prev => [...prev, {
            id: tempId,
            message: text,
            response: null,
            execution_id: null,
            used_memories: [],
            discarded_memories: [],
            pending: true,
        }]);
        setLoading(true);
        try {
            const res = await axios.post(`${API}/chat`, {
                message: text,
                session_id: sessionId,
            }, { timeout: 60000 });
            // Replace temp message with real response
            setMessages(prev => prev.map(m => m.id === tempId ? res.data : m));

            // Fetch execution trace
            if (res.data.execution_id) {
                const execRes = await axios.get(`${API}/execution/${res.data.execution_id}`);
                setExecution(execRes.data);
            }

            // Refresh memories
            fetchMemories();
        } catch (e) {
            console.error('Chat error:', e);
            // Update temp message with error
            setMessages(prev => prev.map(m => m.id === tempId ? {
                ...m,
                response: 'Failed to get response. Please try again.',
                pending: false,
            } : m));
        } finally {
            setLoading(false);
        }
    }, [sessionId, fetchMemories]);

    const handleViewExecution = useCallback(async (executionId) => {
        try {
            const res = await axios.get(`${API}/execution/${executionId}`);
            setExecution(res.data);
        } catch (e) {
            console.error('Failed to fetch execution:', e);
        }
    }, []);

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
