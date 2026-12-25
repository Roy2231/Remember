import { useCallback, useEffect, useState } from 'react';
import { Bot, Plus, RefreshCw, Trash2, X } from 'lucide-react';
import { api, errorMessage } from '@/lib/api';
import { SIGNALS, WEIGHT_PRESETS, compact, fromApiWeights, timeAgo } from '@/lib/format';
import { Badge, Button, Card, CopyButton, Empty, ErrorNote, Field, Input, Loading, Page, PageHeader, Textarea, cx } from '@/components/ui';

function WeightStrip({ weights }) {
    return (
        <div>
            <div className="flex h-2 overflow-hidden rounded-full bg-line">
                {SIGNALS.map((s) => <div key={s.key} className={s.bg} style={{ width: `${(weights[s.key] || 0) * 100}%` }} />)}
            </div>
            <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs sm:grid-cols-4">
                {SIGNALS.map((s) => (
                    <div key={s.key} className="flex justify-between gap-2">
                        <dt className={cx('font-medium', s.text)}>{s.label}</dt>
                        <dd className="num text-muted">{Math.round((weights[s.key] || 0) * 100)}%</dd>
                    </div>
                ))}
            </dl>
        </div>
    );
}

function CreateAgent({ models, onCreated, onCancel }) {
    const preferred = models.find((m) => m.default) || models[0];
    const [name, setName] = useState('');
    const [description, setDescription] = useState('');
    const [category, setCategory] = useState('general');
    const [model, setModel] = useState(preferred?.id || '');
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);

    const submit = async (e) => {
        e.preventDefault();
        setBusy(true);
        setError('');
        try {
            const res = await api.post('/agents', { name: name.trim(), description: description.trim(), category, extractor_model: model || undefined });
            onCreated(res.data);
        } catch (err) {
            setError(errorMessage(err));
        } finally {
            setBusy(false);
        }
    };

    return (
        <Card className="mb-6 p-5">
            <form onSubmit={submit} className="space-y-4">
                <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold">New agent</h2>
                    <button type="button" onClick={onCancel} className="rounded p-1 text-muted hover:bg-sunken" aria-label="Cancel"><X size={16} /></button>
                </div>
                <ErrorNote>{error}</ErrorNote>
                <div className="grid gap-4 sm:grid-cols-2">
                    <Field label="Name"><Input required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder="Support assistant" /></Field>
                    <Field label="Model" hint={models.length ? 'Used for scoring, replies and memory extraction.' : 'No model is configured on the server yet.'}>
                        <select value={model} onChange={(e) => setModel(e.target.value)} className="h-9 w-full rounded-md border border-line bg-surface px-2 text-sm" disabled={!models.length}>
                            {models.map((m) => <option key={m.id} value={m.id}>{m.label}{m.default ? ' (default)' : ''}</option>)}
                        </select>
                    </Field>
                </div>
                <Field label="Description"><Textarea rows={2} maxLength={1000} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What this agent is for (optional)" /></Field>
                <fieldset>
                    <legend className="mb-1.5 text-sm font-medium">What should its memory favour?</legend>
                    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
                        {Object.entries(WEIGHT_PRESETS).map(([id, preset]) => (
                            <label key={id} className={cx('cursor-pointer rounded-md border p-2.5', category === id ? 'border-accent-text bg-accent-soft' : 'border-line hover:bg-sunken')}>
                                <input type="radio" name="category" value={id} checked={category === id} onChange={() => setCategory(id)} className="sr-only" />
                                <span className="block text-sm font-medium">{preset.label}</span>
                                <span className="block text-xs text-muted">{preset.hint}</span>
                            </label>
                        ))}
                    </div>
                </fieldset>
                <WeightStrip weights={WEIGHT_PRESETS[category].weights} />
                <div className="flex justify-end gap-2">
                    <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>
                    <Button type="submit" variant="primary" loading={busy} disabled={!name.trim()}>Create agent</Button>
                </div>
            </form>
        </Card>
    );
}

function AgentDetail({ agent, newKey, onNewKey, onDelete }) {
    const [detail, setDetail] = useState(null);
    const [confirming, setConfirming] = useState(false);
    const [replacing, setReplacing] = useState(false);
    const [error, setError] = useState('');

    const replaceKey = async () => {
        setError('');
        try {
            const res = await api.post(`/agents/${agent.id}/key`);
            onNewKey(agent.id, res.data.api_key);
            setReplacing(false);
        } catch (err) {
            setError(errorMessage(err));
        }
    };

    useEffect(() => {
        setDetail(null);
        setConfirming(false);
        setReplacing(false);
        setError('');
        api.get(`/agents/${agent.id}`).then((r) => setDetail(r.data)).catch(() => setDetail(agent));
    }, [agent]);

    const a = detail || agent;
    return (
        <Card className="p-5">
            <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                    <h2 className="truncate text-base font-semibold">{a.name}</h2>
                    {a.description && <p className="mt-0.5 text-sm text-muted">{a.description}</p>}
                </div>
                <Badge tone="accent">{WEIGHT_PRESETS[a.category]?.label || a.category}</Badge>
            </div>

            <dl className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-4">
                {[['Memories', detail?.memory_count], ['Active', detail?.active_memories], ['End users', detail?.user_count], ['Average score', detail?.avg_score?.toFixed(2)]].map(([label, value]) => (
                    <div key={label}>
                        <dt className="label">{label}</dt>
                        <dd className="num mt-1 text-lg font-semibold">{value ?? '—'}</dd>
                    </div>
                ))}
            </dl>

            <div className="mt-5">
                <div className="label mb-2">API key</div>
                {newKey ? (
                    <div className="rounded-md border border-accent-text bg-accent-soft p-3">
                        <div className="text-sm font-medium">Copy this key now. It will not be shown again.</div>
                        <div className="mt-2 flex items-center gap-2">
                            <code className="min-w-0 flex-1 break-all text-sm">{newKey}</code>
                            <CopyButton text={newKey} />
                        </div>
                    </div>
                ) : (
                    <div className="flex items-center gap-2 rounded-md border border-line bg-sunken px-3 py-2">
                        <code className="min-w-0 flex-1 truncate text-sm">{a.api_key_preview || '...'}</code>
                        {replacing ? (
                            <>
                                <span className="text-xs text-muted">The current key will stop working.</span>
                                <Button size="sm" variant="ghost" onClick={() => setReplacing(false)}>Keep</Button>
                                <Button size="sm" variant="danger" onClick={replaceKey}>Replace</Button>
                            </>
                        ) : (
                            <Button size="sm" variant="ghost" onClick={() => setReplacing(true)}><RefreshCw size={13} /> Replace key</Button>
                        )}
                    </div>
                )}
                <ErrorNote>{error}</ErrorNote>
                <p className="mt-1.5 text-xs text-muted">Requests made with this key only see memories stored through this agent, and use its model and weights. Only a fingerprint of the key is stored, so if you lose it, replace it.</p>
            </div>

            <div className="mt-5">
                <div className="label mb-2">Score weights</div>
                <WeightStrip weights={fromApiWeights(a.scoring_weights)} />
            </div>

            <dl className="mt-5 space-y-1.5 border-t border-line pt-4 text-sm">
                <div className="flex justify-between"><dt className="text-muted">Model</dt><dd className="font-mono text-xs">{a.extractor_model || 'server default'}</dd></div>
                <div className="flex justify-between"><dt className="text-muted">API calls</dt><dd className="num">{compact(agent.api_calls)}</dd></div>
                <div className="flex justify-between"><dt className="text-muted">Created</dt><dd>{timeAgo(a.created_at)}</dd></div>
            </dl>

            <div className="mt-5 flex justify-end gap-2">
                {confirming ? (
                    <>
                        <span className="self-center text-sm text-muted">Delete this agent and its key?</span>
                        <Button size="sm" variant="ghost" onClick={() => setConfirming(false)}>Keep</Button>
                        <Button size="sm" variant="danger" onClick={() => onDelete(agent)}>Delete</Button>
                    </>
                ) : (
                    <Button size="sm" variant="danger" onClick={() => setConfirming(true)}><Trash2 size={14} /> Delete agent</Button>
                )}
            </div>
        </Card>
    );
}

export default function Agents() {
    const [agents, setAgents] = useState(null);
    const [models, setModels] = useState([]);
    const [selected, setSelected] = useState(null);
    const [creating, setCreating] = useState(false);
    // Full keys are sent once, when made. They are kept here only until the page is left.
    const [newKeys, setNewKeys] = useState({});
    const rememberKey = (id, key) => setNewKeys((k) => ({ ...k, [id]: key }));

    const load = useCallback(async () => {
        const res = await api.get('/agents');
        setAgents(res.data);
        return res.data;
    }, []);

    useEffect(() => {
        load().then((list) => setSelected(list[0]?.id || null)).catch(() => setAgents([]));
        api.get('/models').then((r) => setModels(r.data)).catch(() => {});
    }, [load]);

    const remove = async (agent) => {
        await api.delete(`/agents/${agent.id}`);
        const list = await load();
        setSelected(list[0]?.id || null);
    };

    if (!agents) return <Page><Loading /></Page>;
    const current = agents.find((a) => a.id === selected);

    return (
        <Page>
            <PageHeader
                title="Agents"
                description="An agent is a separate memory space with its own API key, model and scoring weights. Use one per product or assistant."
                actions={!creating && <Button variant="primary" onClick={() => setCreating(true)}><Plus size={15} /> New agent</Button>}
            />

            {creating && (
                <CreateAgent
                    models={models}
                    onCancel={() => setCreating(false)}
                    onCreated={async (agent) => { setCreating(false); rememberKey(agent.id, agent.api_key); await load(); setSelected(agent.id); }}
                />
            )}

            {agents.length === 0 && !creating ? (
                <Card><Empty icon={Bot} title="No agents yet" action={<Button variant="primary" onClick={() => setCreating(true)}><Plus size={15} /> New agent</Button>}>
                    Create one to get an API key that keeps its memories apart from everything else.
                </Empty></Card>
            ) : (
                <div className="grid gap-6 lg:grid-cols-[280px_1fr]">
                    <ul className="space-y-2">
                        {agents.map((a) => (
                            <li key={a.id}>
                                <button
                                    onClick={() => setSelected(a.id)}
                                    className={cx('w-full rounded-lg border p-3 text-left transition-colors', a.id === selected ? 'border-accent-text bg-accent-soft' : 'border-line bg-surface hover:bg-sunken')}
                                >
                                    <span className="block truncate text-sm font-medium">{a.name}</span>
                                    <span className="block text-xs text-muted">{WEIGHT_PRESETS[a.category]?.label || a.category} · {compact(a.api_calls)} calls</span>
                                </button>
                            </li>
                        ))}
                    </ul>
                    {current && <AgentDetail agent={current} newKey={newKeys[current.id]} onNewKey={rememberKey} onDelete={remove} />}
                </div>
            )}
        </Page>
    );
}
