import { useEffect, useState } from 'react';
import { Search, Users as UsersIcon } from 'lucide-react';
import { api } from '@/lib/api';
import { compact, ms, timeAgo } from '@/lib/format';
import MemoryCard from '@/components/MemoryCard';
import Trace from '@/components/Trace';
import { SignalLegend } from '@/components/Score';
import { Card, Empty, Input, Loading, Page, PageHeader, Tabs, cx } from '@/components/ui';

function UserDetail({ userId }) {
    const [detail, setDetail] = useState(null);
    const [tab, setTab] = useState('memories');
    const [openTrace, setOpenTrace] = useState(null);

    useEffect(() => {
        setDetail(null);
        setOpenTrace(null);
        api.get(`/dashboard/users/${encodeURIComponent(userId)}`).then((r) => setDetail(r.data)).catch(() => setDetail({ memories: [], chats: [], executions: [] }));
    }, [userId]);

    if (!detail) return <Card><Loading /></Card>;

    return (
        <Card>
            <div className="border-b border-line px-5 py-4">
                <h2 className="break-all font-mono text-sm font-semibold">{userId}</h2>
                <p className="mt-0.5 text-xs text-muted">First seen {timeAgo(detail.user?.first_seen)} · last seen {timeAgo(detail.user?.last_seen)}</p>
            </div>
            <Tabs
                className="px-3"
                value={tab}
                onChange={setTab}
                tabs={[
                    { id: 'memories', label: 'Memories', count: detail.memories.length },
                    { id: 'chats', label: 'Conversations', count: detail.chats.length },
                    { id: 'executions', label: 'Traces', count: detail.executions.length },
                ]}
            />
            <div className="space-y-3 p-5">
                {tab === 'memories' && (detail.memories.length === 0
                    ? <Empty title="No memories for this user" />
                    : <><SignalLegend />{detail.memories.map((m) => <MemoryCard key={m.id} memory={m} />)}</>)}

                {tab === 'chats' && (detail.chats.length === 0
                    ? <Empty title="No conversations yet">Turns sent through POST /api/v1/chat appear here.</Empty>
                    : detail.chats.map((c) => (
                        <div key={c.id} className="rounded-lg border border-line p-3 text-sm">
                            <p><span className="label mr-2">User</span>{c.message}</p>
                            <p className="mt-2 text-muted"><span className="label mr-2">Reply</span>{c.response}</p>
                            <p className="mt-2 text-xs text-faint">{timeAgo(c.timestamp)} · {c.used_memories?.length || 0} memories used</p>
                        </div>
                    )))}

                {tab === 'executions' && (detail.executions.length === 0
                    ? <Empty title="No traces yet" />
                    : detail.executions.map((ex) => (
                        <div key={ex.id} className="rounded-lg border border-line">
                            <button onClick={() => setOpenTrace(openTrace === ex.id ? null : ex.id)} className="flex w-full items-center justify-between px-3 py-2.5 text-left text-sm hover:bg-sunken" aria-expanded={openTrace === ex.id}>
                                <span>{timeAgo(ex.timestamp)}</span>
                                <span className="num text-xs text-muted">{ex.nodes?.length || 0} steps · {ms(ex.total_duration_ms)}</span>
                            </button>
                            {openTrace === ex.id && <div className="border-t border-line p-4"><Trace execution={ex} /></div>}
                        </div>
                    )))}
            </div>
        </Card>
    );
}

export default function Users() {
    const [users, setUsers] = useState(null);
    const [search, setSearch] = useState('');
    const [selected, setSelected] = useState(null);

    useEffect(() => {
        const timer = setTimeout(() => {
            api.get('/dashboard/users', { params: search ? { search } : {} })
                .then((r) => { setUsers(r.data); setSelected((cur) => cur || r.data[0]?.user_id || null); })
                .catch(() => setUsers([]));
        }, 200);
        return () => clearTimeout(timer);
    }, [search]);

    return (
        <Page wide>
            <PageHeader title="End users" description="The people your agents talk to, identified by the user_id your app sends. Each one has a private set of memories." />
            <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
                <div>
                    <div className="relative mb-3">
                        <Search size={14} className="absolute left-2.5 top-2.5 text-faint" />
                        <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by user id" aria-label="Search users" className="pl-8" />
                    </div>
                    {!users ? <Loading /> : users.length === 0 ? (
                        <Card><Empty icon={UsersIcon} title={search ? 'No matches' : 'No end users yet'}>{search ? '' : 'They appear after the first API call that includes a user_id.'}</Empty></Card>
                    ) : (
                        <ul className="space-y-1.5">
                            {users.map((u) => (
                                <li key={u.user_id}>
                                    <button
                                        onClick={() => setSelected(u.user_id)}
                                        className={cx('w-full rounded-lg border p-3 text-left', u.user_id === selected ? 'border-accent-text bg-accent-soft' : 'border-line bg-surface hover:bg-sunken')}
                                    >
                                        <span className="block truncate font-mono text-sm font-medium">{u.user_id}</span>
                                        <span className="block text-xs text-muted">{compact(u.memory_count)} {u.memory_count === 1 ? 'memory' : 'memories'} · seen {timeAgo(u.last_seen)}</span>
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
                <div className="min-w-0">{selected && <UserDetail userId={selected} />}</div>
            </div>
        </Page>
    );
}
