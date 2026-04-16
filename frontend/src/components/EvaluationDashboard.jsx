import { useState, useEffect, useCallback, useMemo } from 'react';
import axios from 'axios';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
    Activity, Clock, Zap, Target, Play, Loader2, CheckCircle2,
    XCircle, BarChart3, Timer, Filter, Brain, Database, AlertTriangle, TrendingUp
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const NODE_LABELS = {
    user_input: 'User Input',
    pinecone_retrieval: 'Vector Retrieval',
    relevance_scorer: 'Relevance Scorer',
    threshold_filter: 'Threshold Filter',
    final_response: 'LLM Response',
    memory_extraction: 'Memory Extraction',
    memory_storage: 'Memory Storage',
};

const CATEGORY_LABELS = {
    question_answering: 'Question Answering',
    retrieval_quality: 'Retrieval Quality',
    multi_hop_reasoning: 'Multi-Hop Reasoning',
    memory_consistency: 'Memory Consistency',
};

const CATEGORY_COLORS = {
    question_answering: 'text-blue-400 border-blue-500/30 bg-blue-500/10',
    retrieval_quality: 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10',
    multi_hop_reasoning: 'text-violet-400 border-violet-500/30 bg-violet-500/10',
    memory_consistency: 'text-amber-400 border-amber-500/30 bg-amber-500/10',
};

function MetricCard({ icon: Icon, label, value, unit, color, sub }) {
    return (
        <div className="bg-zinc-900 border border-zinc-800 rounded-md p-3">
            <div className="flex items-center gap-1.5 mb-1.5">
                <Icon size={12} className={color} />
                <span className="text-[9px] tracking-[0.12em] uppercase font-semibold text-zinc-500">{label}</span>
            </div>
            <div className="flex items-baseline gap-1">
                <span className="text-xl font-heading font-semibold text-zinc-100">{value}</span>
                {unit && <span className="text-[10px] font-mono text-zinc-600">{unit}</span>}
            </div>
            {sub && <p className="text-[9px] font-mono text-zinc-600 mt-1">{sub}</p>}
        </div>
    );
}

function LatencyBar({ label, avg, p50, p95, maxVal }) {
    const scale = maxVal > 0 ? 100 / maxVal : 1;
    return (
        <div className="flex items-center gap-3 py-1.5">
            <span className="text-[10px] font-mono text-zinc-500 w-28 shrink-0 truncate">{label}</span>
            <div className="flex-1 relative h-4 bg-zinc-900 rounded overflow-hidden">
                <div className="absolute inset-y-0 left-0 bg-blue-500/20 rounded" style={{ width: `${p95 * scale}%` }} />
                <div className="absolute inset-y-0 left-0 bg-blue-500/40 rounded" style={{ width: `${p50 * scale}%` }} />
                <div className="absolute inset-y-0 left-0 bg-blue-500 rounded" style={{ width: `${avg * scale}%` }} />
            </div>
            <div className="flex items-center gap-2 shrink-0">
                <span className="text-[9px] font-mono text-blue-400 w-14 text-right">{avg.toFixed(0)}ms</span>
                <span className="text-[9px] font-mono text-zinc-600 w-14 text-right">p95: {p95.toFixed(0)}</span>
            </div>
        </div>
    );
}

function BenchmarkResult({ result }) {
    const catColor = CATEGORY_COLORS[result.category] || 'text-zinc-400 border-zinc-600';
    return (
        <div className={`border border-zinc-800 rounded-md p-3 ${result.passed ? '' : 'border-red-500/20'}`} data-testid={`bench-result-${result.id}`}>
            <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                    {result.passed ? (
                        <CheckCircle2 size={14} className="text-emerald-400 shrink-0" />
                    ) : result.error ? (
                        <AlertTriangle size={14} className="text-amber-400 shrink-0" />
                    ) : (
                        <XCircle size={14} className="text-red-400 shrink-0" />
                    )}
                    <span className="text-xs font-medium text-zinc-200">{result.name}</span>
                </div>
                <div className="flex items-center gap-1.5">
                    <Badge variant="outline" className={`text-[8px] px-1.5 py-0 ${catColor}`}>
                        {CATEGORY_LABELS[result.category] || result.category}
                    </Badge>
                    <span className={`text-xs font-mono font-semibold ${result.overall_score >= 0.7 ? 'text-emerald-400' : result.overall_score >= 0.5 ? 'text-amber-400' : 'text-red-400'}`}>
                        {((result.overall_score || 0) * 100).toFixed(0)}%
                    </span>
                </div>
            </div>

            <p className="text-[10px] text-zinc-500 mb-2">Query: "{result.query}"</p>

            {result.response_preview && (
                <p className="text-[10px] text-zinc-600 mb-2 line-clamp-2">Response: {result.response_preview}</p>
            )}

            {!result.error && (
                <div className="grid grid-cols-4 gap-2">
                    <div className="text-center">
                        <div className="text-[9px] text-zinc-600 mb-0.5">QA Acc</div>
                        <div className="text-[10px] font-mono text-zinc-300">{((result.qa_accuracy || 0) * 100).toFixed(0)}%</div>
                    </div>
                    <div className="text-center">
                        <div className="text-[9px] text-zinc-600 mb-0.5">Retrieval</div>
                        <div className="text-[10px] font-mono text-zinc-300">{((result.retrieval_precision || 0) * 100).toFixed(0)}%</div>
                    </div>
                    <div className="text-center">
                        <div className="text-[9px] text-zinc-600 mb-0.5">Noise Rej</div>
                        <div className="text-[10px] font-mono text-zinc-300">{((result.noise_rejection || 0) * 100).toFixed(0)}%</div>
                    </div>
                    <div className="text-center">
                        <div className="text-[9px] text-zinc-600 mb-0.5">Latency</div>
                        <div className="text-[10px] font-mono text-zinc-300">{result.latency?.total_ms?.toFixed(0) || '—'}ms</div>
                    </div>
                </div>
            )}

            {result.error && (
                <p className="text-[10px] font-mono text-red-400 mt-1">{result.error}</p>
            )}
        </div>
    );
}

export default function EvaluationDashboard() {
    const [metrics, setMetrics] = useState(null);
    const [benchRuns, setBenchRuns] = useState([]);
    const [running, setRunning] = useState(false);
    const [activeSection, setActiveSection] = useState('metrics');

    const fetchMetrics = useCallback(async () => {
        try { const res = await axios.get(`${API}/dashboard/eval/metrics`); setMetrics(res.data); } catch (e) { console.error(e); }
    }, []);

    const fetchBenchmarks = useCallback(async () => {
        try { const res = await axios.get(`${API}/dashboard/eval/benchmark/results`); setBenchRuns(res.data); } catch (e) { console.error(e); }
    }, []);

    useEffect(() => { fetchMetrics(); fetchBenchmarks(); }, [fetchMetrics, fetchBenchmarks]);

    const runBenchmark = async () => {
        setRunning(true);
        try {
            await axios.post(`${API}/dashboard/eval/benchmark`);
            await fetchBenchmarks();
            await fetchMetrics();
        } catch (e) {
            console.error('Benchmark failed:', e);
        } finally {
            setRunning(false);
        }
    };

    const latestRun = benchRuns[0];
    const nodeLatencies = metrics?.node_latencies || {};
    const maxLatency = Math.max(...Object.values(nodeLatencies).map(n => n.p95_ms || 0), 1);

    return (
        <ScrollArea className="h-full" data-testid="evaluation-dashboard">
            <div className="max-w-5xl mx-auto p-6 space-y-6">
                {/* Header */}
                <div className="flex items-center justify-between">
                    <div>
                        <div className="flex items-center gap-2 mb-1">
                            <BarChart3 size={16} className="text-emerald-400" />
                            <h2 className="text-sm font-heading font-semibold text-zinc-200">Evaluation Dashboard</h2>
                        </div>
                        <p className="text-xs text-zinc-500">Live performance metrics + LoCoMo-style memory benchmarks</p>
                    </div>
                    <Button
                        onClick={runBenchmark}
                        disabled={running}
                        className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 text-xs px-4"
                        data-testid="run-benchmark-button"
                    >
                        {running ? <Loader2 size={13} className="mr-1.5 animate-spin" /> : <Play size={13} className="mr-1.5" />}
                        {running ? 'Running...' : 'Run Benchmark'}
                    </Button>
                </div>

                {/* Live Metrics */}
                <div>
                    <h3 className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500 mb-3">Live Performance Metrics</h3>
                    {metrics ? (
                        <>
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                                <MetricCard icon={Timer} label="Avg Latency" value={metrics.avg_total_latency_ms?.toFixed(0) || '0'} unit="ms"
                                    color="text-blue-400" sub={`p50: ${metrics.p50_latency_ms?.toFixed(0)}ms / p95: ${metrics.p95_latency_ms?.toFixed(0)}ms`} />
                                <MetricCard icon={Target} label="Memory Hit Rate" value={`${metrics.memory_hit_rate?.toFixed(1) || '0'}%`}
                                    color="text-emerald-400" sub={`${metrics.total_memories_used} used / ${metrics.total_memories_filtered} filtered`} />
                                <MetricCard icon={Activity} label="Total Executions" value={metrics.total_executions || 0}
                                    color="text-violet-400" />
                                <MetricCard icon={Filter} label="Filter Ratio" value={
                                    metrics.total_memories_used + metrics.total_memories_filtered > 0
                                        ? `${((metrics.total_memories_filtered / (metrics.total_memories_used + metrics.total_memories_filtered)) * 100).toFixed(0)}%`
                                        : '0%'
                                } color="text-amber-400" sub="memories filtered by threshold" />
                            </div>

                            {/* Per-node latency breakdown */}
                            <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-4">
                                <div className="flex items-center gap-2 mb-3">
                                    <Zap size={12} className="text-blue-400" />
                                    <span className="text-[10px] tracking-[0.12em] uppercase font-semibold text-zinc-500">Pipeline Node Latency</span>
                                    <div className="flex items-center gap-3 ml-auto">
                                        <div className="flex items-center gap-1"><div className="w-2 h-2 bg-blue-500 rounded-sm" /><span className="text-[8px] text-zinc-600">avg</span></div>
                                        <div className="flex items-center gap-1"><div className="w-2 h-2 bg-blue-500/40 rounded-sm" /><span className="text-[8px] text-zinc-600">p50</span></div>
                                        <div className="flex items-center gap-1"><div className="w-2 h-2 bg-blue-500/20 rounded-sm" /><span className="text-[8px] text-zinc-600">p95</span></div>
                                    </div>
                                </div>
                                <div className="space-y-0.5">
                                    {Object.entries(nodeLatencies).map(([nid, data]) => (
                                        <LatencyBar
                                            key={nid}
                                            label={NODE_LABELS[nid] || nid}
                                            avg={data.avg_ms}
                                            p50={data.p50_ms}
                                            p95={data.p95_ms}
                                            maxVal={maxLatency}
                                        />
                                    ))}
                                </div>
                            </div>
                        </>
                    ) : (
                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-8 text-center">
                            <Activity size={20} className="text-zinc-700 mx-auto mb-2" />
                            <p className="text-xs text-zinc-600">No execution data yet. Send messages in the Playground to generate metrics.</p>
                        </div>
                    )}
                </div>

                {/* Benchmark History Chart */}
                {benchRuns.length > 1 && (
                    <div>
                        <div className="flex items-center gap-2 mb-3">
                            <TrendingUp size={12} className="text-emerald-400" />
                            <h3 className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500">Benchmark History</h3>
                        </div>
                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-4" data-testid="benchmark-history-chart">
                            <ResponsiveContainer width="100%" height={180}>
                                <LineChart data={benchRuns.slice().reverse().map((r, i) => ({
                                    run: `#${i + 1}`,
                                    score: r.results?.length > 0 ? Math.round(r.results.reduce((s, t) => s + (t.overall_score || 0), 0) / r.results.length * 100) : 0,
                                    passed: r.passed,
                                    total: r.total_cases,
                                    latency: Math.round(r.total_time_ms || 0),
                                }))}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(240 4% 16%)" />
                                    <XAxis dataKey="run" tick={{ fontSize: 10, fill: '#71717a' }} stroke="hsl(240 4% 16%)" />
                                    <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#71717a' }} stroke="hsl(240 4% 16%)" />
                                    <Tooltip
                                        contentStyle={{ background: 'hsl(240 5% 10%)', border: '1px solid hsl(240 4% 16%)', borderRadius: 6, fontSize: 11 }}
                                        labelStyle={{ color: '#d4d4d8' }}
                                        formatter={(v, name) => [name === 'score' ? `${v}%` : `${v}ms`, name === 'score' ? 'Score' : 'Latency']}
                                    />
                                    <Line type="monotone" dataKey="score" stroke="#34d399" strokeWidth={2} dot={{ r: 3, fill: '#34d399' }} />
                                    <Line type="monotone" dataKey="latency" stroke="#60a5fa" strokeWidth={1} dot={{ r: 2, fill: '#60a5fa' }} yAxisId={0} hide />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                )}

                {/* Benchmark Results */}
                <div>
                    <div className="flex items-center justify-between mb-3">
                        <h3 className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500">LoCoMo Benchmark Results</h3>
                        {latestRun && (
                            <div className="flex items-center gap-3">
                                <span className="text-[9px] font-mono text-zinc-600">
                                    {new Date(latestRun.timestamp).toLocaleString()}
                                </span>
                                <Badge variant="outline" className={`text-[9px] px-1.5 py-0 font-mono ${
                                    latestRun.passed === latestRun.total_cases
                                        ? 'border-emerald-500/30 text-emerald-400'
                                        : 'border-amber-500/30 text-amber-400'
                                }`}>
                                    {latestRun.passed}/{latestRun.total_cases} passed
                                </Badge>
                                <span className="text-[9px] font-mono text-zinc-600">{latestRun.total_time_ms?.toFixed(0)}ms total</span>
                            </div>
                        )}
                    </div>

                    {latestRun ? (
                        <div className="space-y-2">
                            {/* Summary bar */}
                            <div className="flex items-center gap-2 p-3 bg-zinc-900/50 border border-zinc-800 rounded-md mb-3">
                                <Brain size={14} className="text-violet-400 shrink-0" />
                                <div className="flex-1">
                                    <div className="flex items-center gap-2">
                                        <span className="text-xs font-medium text-zinc-200">
                                            Overall: {latestRun.results?.length > 0
                                                ? ((latestRun.results.reduce((s, r) => s + (r.overall_score || 0), 0) / latestRun.results.length) * 100).toFixed(0)
                                                : 0}%
                                        </span>
                                        <span className="text-[9px] text-zinc-600">
                                            ({latestRun.passed} passed, {latestRun.failed} failed)
                                        </span>
                                    </div>
                                    <div className="flex gap-0.5 mt-1.5 h-1.5 rounded-full overflow-hidden bg-zinc-800">
                                        {latestRun.results?.map((r, i) => (
                                            <div
                                                key={i}
                                                className={`flex-1 ${r.passed ? 'bg-emerald-500' : 'bg-red-500/60'}`}
                                            />
                                        ))}
                                    </div>
                                </div>
                            </div>

                            {/* Individual results */}
                            {latestRun.results?.map(r => (
                                <BenchmarkResult key={r.id} result={r} />
                            ))}
                        </div>
                    ) : (
                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-md p-8 text-center">
                            <Database size={20} className="text-zinc-700 mx-auto mb-2" />
                            <p className="text-xs text-zinc-600">No benchmarks run yet. Click "Run Benchmark" to evaluate the memory system.</p>
                            <p className="text-[10px] text-zinc-700 mt-1">Tests: QA recall, retrieval quality, multi-hop reasoning, memory consistency</p>
                        </div>
                    )}
                </div>
            </div>
        </ScrollArea>
    );
}
