import { useCallback, useEffect, useState } from 'react';
import { ChevronRight, Gauge, Play } from 'lucide-react';
import { api, errorMessage } from '@/lib/api';
import { ms, pct, timeAgo } from '@/lib/format';
import { Badge, Bar, Button, Card, Empty, ErrorNote, Loading, Page, PageHeader, Stat, cx } from '@/components/ui';

const STEP_NAMES = {
    user_input: 'Input', memory_retrieval: 'Retrieval', pinecone_retrieval: 'Retrieval', relevance_scorer: 'Relevance scoring',
    threshold_filter: 'Threshold filter', final_response: 'Reply', memory_extraction: 'Memory extraction', memory_storage: 'Storage',
};

function Latencies({ nodes }) {
    const rows = Object.entries(nodes || {}).filter(([id]) => id !== 'user_input');
    const max = Math.max(...rows.map(([, v]) => v.p95_ms), 1);
    return (
        <table className="w-full text-sm">
            <thead>
                <tr className="text-left">
                    <th className="label pb-2 font-medium">Step</th>
                    <th className="label w-1/3 pb-2 font-medium">Typical</th>
                    <th className="label pb-2 text-right font-medium">p50</th>
                    <th className="label pb-2 text-right font-medium">p95</th>
                </tr>
            </thead>
            <tbody>
                {rows.map(([id, v]) => (
                    <tr key={id}>
                        <td className="py-1.5 pr-3">{STEP_NAMES[id] || id}</td>
                        <td className="py-1.5 pr-3"><Bar value={v.p50_ms} max={max} /></td>
                        <td className="num py-1.5 text-right text-muted">{ms(v.p50_ms)}</td>
                        <td className="num py-1.5 text-right text-muted">{ms(v.p95_ms)}</td>
                    </tr>
                ))}
            </tbody>
        </table>
    );
}

function CaseRow({ result }) {
    const [open, setOpen] = useState(false);
    const measures = [['Answer accuracy', result.qa_accuracy], ['Retrieval precision', result.retrieval_precision], ['Noise rejection', result.noise_rejection], ['Consistency', result.consistency]];
    return (
        <li>
            <button onClick={() => setOpen(!open)} className="flex w-full items-center gap-3 px-4 py-2.5 text-left hover:bg-sunken" aria-expanded={open}>
                <ChevronRight size={14} className={cx('shrink-0 text-faint transition-transform', open && 'rotate-90')} />
                <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium">{result.name}</span>
                    <span className="block text-xs text-muted">{result.category}</span>
                </span>
                <span className="num text-sm">{pct(result.overall_score)}</span>
                <Badge tone={result.passed ? 'ok' : 'bad'}>{result.passed ? 'pass' : 'fail'}</Badge>
            </button>
            {open && (
                <div className="space-y-3 bg-sunken px-4 py-3 text-sm">
                    {result.error ? <ErrorNote>{result.error}</ErrorNote> : (
                        <>
                            <p><span className="label mr-2">Query</span>{result.query}</p>
                            <p className="text-muted"><span className="label mr-2">Reply</span>{result.response_preview}</p>
                            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                                {measures.map(([label, value]) => (
                                    <div key={label}>
                                        <dt className="text-xs text-muted">{label}</dt>
                                        <dd className="num font-medium">{pct(value)}</dd>
                                    </div>
                                ))}
                            </dl>
                            <p className="num text-xs text-muted">{result.memories_retrieved} of {result.memories_stored} memories used · {ms(result.latency?.total_ms)}</p>
                        </>
                    )}
                </div>
            )}
        </li>
    );
}

export default function Evaluation() {
    const [metrics, setMetrics] = useState(null);
    const [runs, setRuns] = useState([]);
    const [running, setRunning] = useState(false);
    const [error, setError] = useState('');
    const [shownRun, setShownRun] = useState(null);

    const load = useCallback(async () => {
        api.get('/dashboard/eval/metrics').then((r) => setMetrics(r.data)).catch(() => setMetrics({}));
        api.get('/dashboard/eval/benchmark/results').then((r) => { setRuns(r.data); setShownRun((cur) => cur || r.data[0]?.id || null); }).catch(() => {});
    }, []);
    useEffect(() => { load(); }, [load]);

    const run = async () => {
        setRunning(true);
        setError('');
        try {
            const res = await api.post('/dashboard/eval/benchmark', null, { timeout: 300000 });
            setShownRun(res.data.id);
            await load();
        } catch (e) {
            setError(errorMessage(e, 'The benchmark did not finish.'));
        } finally {
            setRunning(false);
        }
    };

    if (!metrics) return <Page><Loading /></Page>;
    const current = runs.find((r) => r.id === shownRun);

    return (
        <Page>
            <PageHeader title="Evaluation" description="How fast the pipeline is on real traffic, and how well it answers a fixed set of memory test cases." />

            <h2 className="mb-3 text-base font-semibold">Live traffic</h2>
            {metrics.total_executions > 0 ? (
                <>
                    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                        <Stat label="Turns traced" value={metrics.total_executions} hint="most recent 200" />
                        <Stat label="Typical latency" value={ms(metrics.p50_latency_ms)} hint={`average ${ms(metrics.avg_total_latency_ms)}`} />
                        <Stat label="Slow turns (p95)" value={ms(metrics.p95_latency_ms)} />
                        <Stat label="Used a memory" value={`${metrics.memory_hit_rate}%`} hint={`${metrics.total_memories_used} used · ${metrics.total_memories_filtered} left out`} />
                    </div>
                    <Card className="mt-4 p-5">
                        <div className="label mb-3">Where the time goes</div>
                        <Latencies nodes={metrics.node_latencies} />
                    </Card>
                </>
            ) : (
                <Card><Empty icon={Gauge} title="No traffic yet">Figures appear after the first chat turn, from the playground or the API.</Empty></Card>
            )}

            <div className="mb-3 mt-8 flex flex-wrap items-center justify-between gap-3">
                <div>
                    <h2 className="text-base font-semibold">Benchmark</h2>
                    <p className="text-sm text-muted">Stores known facts, asks questions about them, and checks the replies. Makes one model call per case.</p>
                </div>
                <Button variant="primary" onClick={run} loading={running}>{!running && <Play size={14} />}{running ? 'Running…' : 'Run benchmark'}</Button>
            </div>
            <ErrorNote>{error}</ErrorNote>

            {runs.length === 0 ? (
                <Card><Empty title="No benchmark runs yet">Run it once to get a baseline, then again after changing models or weights.</Empty></Card>
            ) : (
                <div className="grid gap-4 lg:grid-cols-[220px_1fr]">
                    <ul className="space-y-1.5">
                        {runs.map((r) => (
                            <li key={r.id}>
                                <button onClick={() => setShownRun(r.id)} className={cx('w-full rounded-lg border p-3 text-left', r.id === shownRun ? 'border-accent-text bg-accent-soft' : 'border-line bg-surface hover:bg-sunken')}>
                                    <span className="num block text-sm font-medium">{r.passed}/{r.total_cases} passed</span>
                                    <span className="block text-xs text-muted">{timeAgo(r.timestamp)} · {ms(r.total_time_ms)}</span>
                                    <Bar value={r.passed} max={r.total_cases} className="bg-ok" />
                                </button>
                            </li>
                        ))}
                    </ul>
                    {current && <Card className="overflow-hidden"><ul className="divide-y divide-line">{current.results.map((res) => <CaseRow key={res.id} result={res} />)}</ul></Card>}
                </div>
            )}
        </Page>
    );
}
