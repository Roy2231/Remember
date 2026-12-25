import { useCallback, useEffect, useState } from 'react';
import { ExternalLink } from 'lucide-react';
import { api, errorMessage, setToken } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { timeAgo } from '@/lib/format';
import { Badge, Button, Card, ErrorNote, Field, Input, Loading, Page, PageHeader } from '@/components/ui';

/** Erases the signed-in account's whole workspace. Only shown on servers with sign-in. */
function DeleteAccount() {
    const { user } = useAuth();
    const [typed, setTyped] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    if (!user) return null;

    const erase = async (e) => {
        e.preventDefault();
        setBusy(true);
        try {
            await api.delete('/account');
            setToken(null);
            window.location.assign('/');
        } catch (err) {
            setError(errorMessage(err));
            setBusy(false);
        }
    };

    return (
        <Card className="mt-6 p-5">
            <div className="font-medium">Delete my data</div>
            <p className="mt-1 text-sm text-muted">
                Permanently erases everything in your workspace: agents, API keys, end users, sessions, traces, memories and
                your saved model key. Your API keys stop working at once. This cannot be undone.
            </p>
            <form onSubmit={erase} className="mt-4 flex flex-wrap items-end gap-3">
                <label className="min-w-[220px] flex-1">
                    <span className="mb-1.5 block text-sm">Type <span className="font-mono">{user.login}</span> to confirm</span>
                    <Input value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" aria-label="Your GitHub username" />
                </label>
                <Button type="submit" variant="danger" loading={busy} disabled={typed.trim() !== user.login}>Delete everything</Button>
            </form>
            <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>
        </Card>
    );
}

/** Which language model answers for this account: the server's shared one, or the account's own key. */
export default function ModelKey() {
    const [setting, setSetting] = useState(null);
    const [provider, setProvider] = useState('');
    const [model, setModel] = useState('');
    const [apiKey, setApiKey] = useState('');
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);

    const load = useCallback(() => api.get('/settings/model').then((r) => {
        setSetting(r.data);
        setProvider((p) => p || r.data.own?.provider || r.data.providers[0]?.id || '');
        setModel((m) => m || r.data.own?.model || '');
    }).catch((err) => setError(errorMessage(err))), []);
    useEffect(() => { load(); }, [load]);

    if (!setting) return <Page><Loading /><ErrorNote>{error}</ErrorNote></Page>;
    const { own, shared, providers, can_store: canStore } = setting;
    const chosen = providers.find((p) => p.id === provider);

    const save = async (e) => {
        e.preventDefault();
        setBusy(true);
        setError('');
        try {
            await api.put('/settings/model', { provider, model: model.trim() || chosen.example_model, api_key: apiKey.trim() });
            setApiKey('');
            await load();
        } catch (err) {
            setError(errorMessage(err));
        } finally {
            setBusy(false);
        }
    };

    const remove = async () => { await api.delete('/settings/model'); setModel(''); load(); };

    return (
        <Page>
            <PageHeader
                title="Model and account"
                description="Remember uses a language model to score, write and extract memories. Add a key of your own and your requests run on your account with that service, with no daily limit here."
            />

            <Card className="mb-6 p-5">
                <div className="label mb-2">In use now</div>
                {own ? (
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="min-w-0">
                            <div className="font-medium">{own.model} <Badge tone="accent">your {own.provider_label} key</Badge></div>
                            <div className="mt-1 text-sm text-muted">
                                Key <span className="font-mono text-xs">{own.key_preview}</span>, saved {timeAgo(own.updated_at)}. It is stored encrypted and only used for your requests.
                            </div>
                        </div>
                        <Button variant="danger" size="sm" onClick={remove}>Remove key</Button>
                    </div>
                ) : shared.available ? (
                    <div>
                        <div className="font-medium">The shared model on this server</div>
                        <div className="mt-1 text-sm text-muted">
                            {shared.daily_limit
                                ? `You have used ${shared.used_today} of ${shared.daily_limit} free requests today. Add your own key below to remove the limit.`
                                : 'No key of your own is needed. You can still add one below to use a different model.'}
                        </div>
                    </div>
                ) : (
                    <div>
                        <div className="font-medium">No model yet</div>
                        <div className="mt-1 text-sm text-muted">This server has no shared model. Add your own key below to use the playground and the API.</div>
                    </div>
                )}
            </Card>

            {canStore ? (
                <Card className="p-5">
                    <form onSubmit={save} className="space-y-4">
                        <Field label="Service">
                            <div className="flex flex-wrap gap-2">
                                {providers.map((p) => (
                                    <button
                                        key={p.id}
                                        type="button"
                                        onClick={() => { setProvider(p.id); setModel(''); }}
                                        aria-pressed={provider === p.id}
                                        className={`rounded-md border px-3 py-1.5 text-sm ${provider === p.id ? 'border-accent-text bg-accent-soft font-medium text-accent-text' : 'border-line text-muted hover:text-ink'}`}
                                    >
                                        {p.label}
                                    </button>
                                ))}
                            </div>
                        </Field>
                        <Field label="Model" hint={chosen ? `The model name exactly as ${chosen.label} writes it. Leave empty to use ${chosen.example_model}.` : ''}>
                            <Input value={model} onChange={(e) => setModel(e.target.value)} maxLength={200} placeholder={chosen?.example_model} />
                        </Field>
                        <Field label="API key" hint="Checked with one small request before it is saved. It is never shown again.">
                            <Input type="password" autoComplete="off" value={apiKey} onChange={(e) => setApiKey(e.target.value)} maxLength={400} placeholder="Paste your key" />
                        </Field>
                        <ErrorNote>{error}</ErrorNote>
                        <div className="flex flex-wrap items-center gap-4">
                            <Button type="submit" variant="primary" loading={busy} disabled={apiKey.trim().length < 8}>{own ? 'Replace key' : 'Save key'}</Button>
                            {chosen && (
                                <a href={chosen.keys_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm text-muted hover:text-ink">
                                    Get a {chosen.label} key <ExternalLink size={13} />
                                </a>
                            )}
                        </div>
                    </form>
                </Card>
            ) : (
                <Card className="p-5 text-sm text-muted">
                    This server is not set up to store model keys. Whoever runs it sets the model in the server's settings (see the README).
                </Card>
            )}

            <DeleteAccount />
        </Page>
    );
}
