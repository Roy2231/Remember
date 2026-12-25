import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowUp, Brain, MessageSquare, PanelRight, Plus, Search, Trash2, X } from 'lucide-react';
import { api, errorMessage } from '@/lib/api';
import { timeAgo } from '@/lib/format';
import MemoryCard from '@/components/MemoryCard';
import Trace from '@/components/Trace';
import { SignalLegend } from '@/components/Score';
import { Badge, Button, Empty, ErrorNote, Input, Spinner, Tabs, Textarea, cx } from '@/components/ui';

function Sessions({ sessions, current, onSelect, onCreate, onDelete }) {
    return (
        <div className="flex h-full flex-col">
            <div className="flex items-center justify-between px-3 py-3">
                <span className="label">Sessions</span>
                <button onClick={onCreate} className="rounded p-1 text-muted hover:bg-sunken hover:text-ink" aria-label="New session" title="New session"><Plus size={16} /></button>
            </div>
            <ul className="flex-1 space-y-0.5 overflow-y-auto px-2 pb-2">
                {sessions.map((s) => (
                    <li key={s.id} className="group relative">
                        <button
                            onClick={() => onSelect(s.id)}
                            className={cx('w-full rounded-md px-2 py-1.5 text-left', s.id === current ? 'bg-accent-soft' : 'hover:bg-sunken')}
                        >
                            <span className={cx('block truncate text-sm', s.id === current ? 'font-medium text-accent-text' : 'text-ink')}>{s.name}</span>
                            <span className="block text-xs text-muted">{s.message_count} turn{s.message_count === 1 ? '' : 's'} · {timeAgo(s.last_activity)}</span>
                        </button>
                        <button
                            onClick={() => onDelete(s.id)}
                            className="absolute right-1 top-1.5 hidden rounded p-1 text-faint hover:text-bad group-hover:block"
                            aria-label={`Delete ${s.name}`}
                        >
                            <Trash2 size={13} />
                        </button>
                    </li>
                ))}
            </ul>
        </div>
    );
}

function Turn({ turn, selected, onSelect }) {
    return (
        <div className="space-y-2">
            <div className="flex justify-end">
                <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-accent px-3.5 py-2 text-sm text-accent-fg">{turn.message}</div>
            </div>
            <div className="max-w-[85%]">
                <div className="whitespace-pre-wrap rounded-2xl rounded-bl-sm border border-line bg-surface px-3.5 py-2 text-sm leading-relaxed">{turn.response}</div>
                <button
                    onClick={() => onSelect(turn)}
                    className={cx('mt-1 inline-flex items-center gap-1.5 rounded px-1.5 py-0.5 text-xs', selected ? 'bg-accent-soft text-accent-text' : 'text-muted hover:text-ink')}
                >
                    <Brain size={12} />
                    {turn.used_memories?.length || 0} used
                    {turn.discarded_memories?.length > 0 && ` · ${turn.discarded_memories.length} left out`}
                    {' · view trace'}
                </button>
            </div>
        </div>
    );
}

export default function Playground() {
    const [sessions, setSessions] = useState([]);
    const [sessionId, setSessionId] = useState(null);
    const [turns, setTurns] = useState([]);
    const [memories, setMemories] = useState([]);
    const [execution, setExecution] = useState(null);
    const [selectedTurn, setSelectedTurn] = useState(null);
    const [panel, setPanel] = useState('trace');
    const [scope, setScope] = useState('session');
    const [search, setSearch] = useState('');
    const [draft, setDraft] = useState('');
    const [sending, setSending] = useState(false);
    const [error, setError] = useState('');
    const bottom = useRef(null);
    const started = useRef(false);
    // On small screens the inspector is a full-screen sheet opened on demand.
    const [sheetOpen, setSheetOpen] = useState(false);

    const loadSessions = useCallback(async () => {
        const res = await api.get('/sessions');
        setSessions(res.data);
        return res.data;
    }, []);

    const loadMemories = useCallback(async (sid, which) => {
        try {
            const res = await api.get('/memories', { params: which === 'session' && sid ? { session_id: sid } : {} });
            setMemories(res.data);
        } catch { /* keep what is shown */ }
    }, []);

    const showTrace = useCallback(async (turn) => {
        setSelectedTurn(turn.id);
        setPanel('trace');
        try { setExecution((await api.get(`/execution/${turn.execution_id}`)).data); } catch { setExecution(null); }
    }, []);

    const openSession = useCallback(async (sid) => {
        setSessionId(sid);
        setExecution(null);
        setSelectedTurn(null);
        setError('');
        try {
            const res = await api.get('/chat/history', { params: { session_id: sid } });
            setTurns(res.data);
            if (res.data.length) showTrace(res.data[res.data.length - 1]);
        } catch { setTurns([]); }
    }, [showTrace]);

    const createSession = useCallback(async () => {
        const res = await api.post('/sessions');
        await loadSessions();
        openSession(res.data.id);
    }, [loadSessions, openSession]);

    useEffect(() => {
        if (started.current) return; // StrictMode runs effects twice in development
        started.current = true;
        loadSessions().then((list) => (list.length ? openSession(list[0].id) : createSession())).catch((e) => setError(errorMessage(e)));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    useEffect(() => { loadMemories(sessionId, scope); }, [sessionId, scope, loadMemories]);
    useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }); }, [turns, sending]);

    const deleteSession = async (sid) => {
        await api.delete(`/sessions/${sid}`);
        const list = await loadSessions();
        if (sid === sessionId) (list.length ? openSession(list[0].id) : createSession());
    };

    const send = async () => {
        const message = draft.trim();
        if (!message || sending || !sessionId) return;
        setDraft('');
        setError('');
        setSending(true);
        try {
            const res = await api.post('/chat', { message, session_id: sessionId }, { timeout: 120000 });
            setTurns((prev) => [...prev, res.data]);
            showTrace(res.data);
            loadMemories(sessionId, scope);
            loadSessions();
        } catch (e) {
            setDraft(message);
            setError(errorMessage(e, 'The message could not be sent.'));
        } finally {
            setSending(false);
        }
    };

    const refresh = () => loadMemories(sessionId, scope);
    const onToggle = async (m) => { await api.patch(`/memories/${m.id}/toggle`); refresh(); };
    const onDelete = async (m) => { await api.delete(`/memories/${m.id}`); refresh(); };
    const onFeedback = async (m, delta) => {
        const score = Math.min(1, Math.max(0, (m.feedback ?? 0.5) + delta));
        await api.post(`/memories/${m.id}/feedback`, { score });
        refresh();
    };

    const shown = memories.filter((m) => m.text.toLowerCase().includes(search.toLowerCase()));

    return (
        <div className="flex h-full">
            <aside className="hidden w-52 shrink-0 border-r border-line bg-surface lg:block">
                <Sessions sessions={sessions} current={sessionId} onSelect={openSession} onCreate={createSession} onDelete={deleteSession} />
            </aside>

            <section className="flex min-w-0 flex-1 flex-col" aria-label="Chat">
                <div className="flex items-center gap-2 border-b border-line px-4 py-2 lg:hidden">
                    <select value={sessionId || ''} onChange={(e) => openSession(e.target.value)} className="h-8 flex-1 rounded-md border border-line bg-surface px-2 text-sm" aria-label="Session">
                        {sessions.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                    </select>
                    <Button size="sm" onClick={createSession}><Plus size={14} /> New</Button>
                    <Button size="icon" className="md:hidden" onClick={() => setSheetOpen(true)} aria-label="Open inspector"><PanelRight size={15} /></Button>
                </div>

                <div className="flex-1 overflow-y-auto px-4 py-5">
                    <div className="mx-auto max-w-2xl space-y-5">
                        {turns.length === 0 && !sending && (
                            <Empty icon={MessageSquare} title="Say something worth remembering">
                                Try “I’m a backend developer and I prefer Python.” Then ask about it in a later message and watch which memories are used.
                            </Empty>
                        )}
                        {turns.map((t) => <Turn key={t.id} turn={t} selected={t.id === selectedTurn} onSelect={(turn) => { showTrace(turn); setSheetOpen(true); }} />)}
                        {sending && <div className="flex items-center gap-2 text-sm text-muted"><Spinner /> Running the pipeline…</div>}
                        <div ref={bottom} />
                    </div>
                </div>

                <div className="border-t border-line bg-surface px-4 py-3">
                    <div className="mx-auto max-w-2xl space-y-2">
                        <ErrorNote>{error}</ErrorNote>
                        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="flex items-end gap-2">
                            <Textarea
                                rows={1}
                                value={draft}
                                onChange={(e) => setDraft(e.target.value)}
                                onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }}
                                placeholder="Message…"
                                aria-label="Message"
                                className="max-h-40 min-h-[36px] resize-none"
                            />
                            <Button type="submit" variant="primary" size="icon" className="h-9 w-9" disabled={!draft.trim() || sending} aria-label="Send"><ArrowUp size={16} /></Button>
                        </form>
                    </div>
                </div>
            </section>

            <aside
                className={cx('shrink-0 flex-col border-l border-line bg-surface md:static md:flex md:w-[380px]', sheetOpen ? 'fixed inset-0 z-30 flex' : 'hidden')}
                aria-label="Inspector"
            >
                <div className="flex items-center justify-between border-b border-line px-4 py-2 md:hidden">
                    <span className="text-sm font-medium">Inspector</span>
                    <button onClick={() => setSheetOpen(false)} className="rounded p-1.5 text-muted hover:bg-sunken" aria-label="Close inspector"><X size={16} /></button>
                </div>
                <Tabs
                    className="px-2 pt-1"
                    value={panel}
                    onChange={setPanel}
                    tabs={[{ id: 'trace', label: 'Trace' }, { id: 'memories', label: 'Memories', count: memories.length }]}
                />
                <div className="min-h-0 flex-1 overflow-y-auto p-4">
                    {panel === 'trace' && (execution
                        ? <Trace execution={execution} />
                        : <Empty icon={Brain} title="No trace yet">Send a message to see each step the pipeline took and how long it spent there.</Empty>)}

                    {panel === 'memories' && (
                        <div className="space-y-3">
                            <div className="flex gap-2">
                                <div className="relative flex-1">
                                    <Search size={14} className="absolute left-2.5 top-2.5 text-faint" />
                                    <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search memories" aria-label="Search memories" className="pl-8" />
                                </div>
                                <select value={scope} onChange={(e) => setScope(e.target.value)} className="h-9 rounded-md border border-line bg-surface px-2 text-sm" aria-label="Which memories">
                                    <option value="session">This session</option>
                                    <option value="all">All memories</option>
                                </select>
                            </div>
                            <SignalLegend />
                            {shown.length === 0
                                ? <Empty icon={Brain} title={memories.length ? 'No matches' : 'Nothing remembered yet'}>{memories.length ? '' : 'Facts are extracted from each turn and appear here.'}</Empty>
                                : shown.map((m) => <MemoryCard key={m.id} memory={m} onToggle={onToggle} onDelete={onDelete} onFeedback={onFeedback} />)}
                        </div>
                    )}
                </div>
                {panel === 'trace' && execution && (
                    <div className="border-t border-line px-4 py-2 text-xs text-muted">
                        <Badge>Tip</Badge> Open a step to see the memories and scores behind it.
                    </div>
                )}
            </aside>
        </div>
    );
}
