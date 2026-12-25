import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Check, Circle } from 'lucide-react';
import { api } from '@/lib/api';
import { compact, ms } from '@/lib/format';
import { Card, Loading, Page, PageHeader, Stat, cx } from '@/components/ui';

function Step({ done, title, body, to, cta }) {
    return (
        <li className="flex items-start gap-3 py-3">
            <span className={cx('mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full', done ? 'bg-ok/15 text-ok' : 'text-faint')}>
                {done ? <Check size={13} /> : <Circle size={14} />}
            </span>
            <div className="min-w-0 flex-1">
                <div className={cx('text-sm font-medium', done && 'text-muted')}>{title}</div>
                <p className="text-sm text-muted">{body}</p>
            </div>
            {!done && to && (
                <Link to={to} className="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-accent-text hover:underline">
                    {cta} <ArrowRight size={14} />
                </Link>
            )}
        </li>
    );
}

export default function Overview() {
    const [stats, setStats] = useState(null);
    const [models, setModels] = useState(null);
    const [metrics, setMetrics] = useState(null);

    useEffect(() => {
        api.get('/dashboard/stats').then((r) => setStats(r.data)).catch(() => setStats({}));
        api.get('/models').then((r) => setModels(r.data)).catch(() => setModels([]));
        api.get('/dashboard/eval/metrics').then((r) => setMetrics(r.data)).catch(() => {});
    }, []);

    if (!stats) return <Page><Loading /></Page>;

    const hasModel = (models || []).length > 0;
    const steps = [
        { done: hasModel, title: 'Connect a language model', body: hasModel ? `${models.length} model${models.length === 1 ? '' : 's'} available.` : 'Set an API key or a local model in the server’s environment, then restart it.', to: '/integrations', cta: 'How' },
        { done: stats.total_chats > 0, title: 'Try it in the playground', body: 'Chat, then watch what was remembered and why.', to: '/playground', cta: 'Open' },
        { done: stats.total_api_keys > 0, title: 'Create an API key', body: 'Required when sign-in is on. Otherwise optional, for tracking usage per app.', to: '/keys', cta: 'Create' },
        { done: stats.total_api_calls > 0, title: 'Make your first API call', body: 'Store a memory or send a chat turn from your own code.', to: '/integrations', cta: 'See examples' },
    ];
    const remaining = steps.filter((s) => !s.done).length;

    return (
        <Page>
            <PageHeader title="Overview" description="What your memory layer holds and how much it is being used." />

            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <Stat label="Memories" value={compact(stats.total_memories)} />
                <Stat label="End users" value={compact(stats.total_users)} />
                <Stat label="API calls" value={compact(stats.total_api_calls)} hint={`${stats.total_api_keys || 0} active key${stats.total_api_keys === 1 ? '' : 's'}`} />
                <Stat label="Chat turns" value={compact(stats.total_chats)} hint={`${stats.total_sessions || 0} playground sessions`} />
            </div>

            <div className="mt-6 grid gap-6 lg:grid-cols-5">
                <Card className="p-5 lg:col-span-3">
                    <div className="flex items-baseline justify-between">
                        <h2 className="text-base font-semibold">Getting started</h2>
                        <span className="text-xs text-muted">{remaining === 0 ? 'All done' : `${remaining} left`}</span>
                    </div>
                    <ul className="mt-2 divide-y divide-line">{steps.map((s) => <Step key={s.title} {...s} />)}</ul>
                </Card>

                <Card className="p-5 lg:col-span-2">
                    <h2 className="text-base font-semibold">Pipeline health</h2>
                    {metrics && metrics.total_executions > 0 ? (
                        <dl className="mt-3 space-y-3 text-sm">
                            <div className="flex justify-between"><dt className="text-muted">Turns traced</dt><dd className="num font-medium">{metrics.total_executions}</dd></div>
                            <div className="flex justify-between"><dt className="text-muted">Typical latency</dt><dd className="num font-medium">{ms(metrics.p50_latency_ms)}</dd></div>
                            <div className="flex justify-between"><dt className="text-muted">Slow turns (p95)</dt><dd className="num font-medium">{ms(metrics.p95_latency_ms)}</dd></div>
                            <div className="flex justify-between"><dt className="text-muted">Turns that used a memory</dt><dd className="num font-medium">{metrics.memory_hit_rate}%</dd></div>
                        </dl>
                    ) : (
                        <p className="mt-2 text-sm text-muted">Latency and memory-use figures appear here after the first chat turn.</p>
                    )}
                    <Link to="/evaluation" className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-accent-text hover:underline">
                        Evaluation <ArrowRight size={14} />
                    </Link>
                </Card>
            </div>
        </Page>
    );
}
