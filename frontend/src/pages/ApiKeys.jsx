import { useCallback, useEffect, useState } from 'react';
import { KeyRound, Plus } from 'lucide-react';
import { api, errorMessage } from '@/lib/api';
import { compact, timeAgo } from '@/lib/format';
import { Badge, Button, Card, CopyButton, Empty, ErrorNote, Input, Loading, Page, PageHeader } from '@/components/ui';

export default function ApiKeys() {
    const [keys, setKeys] = useState(null);
    const [name, setName] = useState('');
    const [created, setCreated] = useState(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);

    const load = useCallback(() => api.get('/dashboard/api-keys').then((r) => setKeys(r.data)).catch(() => setKeys([])), []);
    useEffect(() => { load(); }, [load]);

    const create = async (e) => {
        e.preventDefault();
        setBusy(true);
        setError('');
        try {
            setCreated((await api.post('/dashboard/api-keys', { name: name.trim() })).data);
            setName('');
            load();
        } catch (err) {
            setError(errorMessage(err));
        } finally {
            setBusy(false);
        }
    };

    const revoke = async (key) => { await api.delete(`/dashboard/api-keys/${key.id}`); load(); };

    if (!keys) return <Page><Loading /></Page>;
    const active = keys.filter((k) => k.active);
    const revoked = keys.filter((k) => !k.active);

    return (
        <Page>
            <PageHeader title="API keys" description="Keys connect your apps, scripts and coding tools to your workspace. They are required when sign-in is switched on and optional otherwise. A revoked key stops working. Send one in the X-API-Key header." />

            <Card className="mb-6 p-5">
                <form onSubmit={create} className="flex flex-wrap items-end gap-3">
                    <label className="min-w-[220px] flex-1">
                        <span className="mb-1.5 block text-sm font-medium">New key</span>
                        <Input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} placeholder="What is it for? e.g. Production backend" />
                    </label>
                    <Button type="submit" variant="primary" loading={busy} disabled={!name.trim()}><Plus size={15} /> Create key</Button>
                </form>
                <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>

                {created && (
                    <div className="mt-4 rounded-md border border-ok/30 bg-ok/10 p-3">
                        <div className="text-sm font-medium">Copy “{created.name}” now — it will not be shown again.</div>
                        <div className="mt-2 flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2">
                            <code className="min-w-0 flex-1 break-all text-sm">{created.key}</code>
                            <CopyButton text={created.key} />
                        </div>
                    </div>
                )}
            </Card>

            <Card>
                {keys.length === 0 ? (
                    <Empty icon={KeyRound} title="No keys yet">Create a key above. Agents also come with their own key.</Empty>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                            <thead>
                                <tr className="border-b border-line text-left">
                                    {['Name', 'Key', 'Calls', 'Last used', 'Created', ''].map((h) => <th key={h} className="label px-4 py-2.5 font-medium">{h}</th>)}
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-line">
                                {[...active, ...revoked].map((k) => (
                                    <tr key={k.id} className={k.active ? '' : 'text-faint'}>
                                        <td className="px-4 py-3 font-medium">{k.name} {k.agent_id && <Badge tone="accent">agent</Badge>}</td>
                                        <td className="px-4 py-3 font-mono text-xs">{k.key_preview}</td>
                                        <td className="num px-4 py-3">{compact(k.usage_count)}</td>
                                        <td className="px-4 py-3">{k.last_used ? timeAgo(k.last_used) : 'never'}</td>
                                        <td className="px-4 py-3">{timeAgo(k.created_at)}</td>
                                        <td className="px-4 py-3 text-right">
                                            {k.active ? <Button size="sm" variant="danger" onClick={() => revoke(k)}>Revoke</Button> : <Badge>revoked</Badge>}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </Card>
        </Page>
    );
}
