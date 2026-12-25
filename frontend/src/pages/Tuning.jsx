import { useEffect, useMemo, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import { api } from '@/lib/api';
import { DEFAULT_THRESHOLD, SIGNALS, WEIGHT_PRESETS, finalScore } from '@/lib/format';
import { ScoreBar, ScoreValue, SignalLegend } from '@/components/Score';
import { Badge, Button, Card, Empty, Page, PageHeader, Range, cx } from '@/components/ui';

const SAMPLE = { relevance: 0.7, recency: 0.5, frequency: 0.3, feedback: 0.6 };

export default function Tuning() {
    const [preset, setPreset] = useState('general');
    const [weights, setWeights] = useState(WEIGHT_PRESETS.general.weights);
    const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
    const [sample, setSample] = useState(SAMPLE);
    const [memories, setMemories] = useState([]);

    useEffect(() => { api.get('/memories').then((r) => setMemories(r.data.slice(0, 30))).catch(() => {}); }, []);

    const total = SIGNALS.reduce((sum, s) => sum + weights[s.key], 0);
    const sampleScore = finalScore(sample, weights);
    const ranked = useMemo(
        () => memories.map((m) => ({ ...m, score: finalScore(m, weights) })).sort((a, b) => b.score - a.score),
        [memories, weights],
    );
    const kept = ranked.filter((m) => m.score >= threshold).length;

    const choosePreset = (id) => { setPreset(id); setWeights(WEIGHT_PRESETS[id].weights); };
    const setWeight = (key, value) => { setPreset(null); setWeights((w) => ({ ...w, [key]: value })); };
    const normalise = () => setWeights((w) => Object.fromEntries(SIGNALS.map((s) => [s.key, Math.round((w[s.key] / total) * 100) / 100])));
    const reset = () => { choosePreset('general'); setThreshold(DEFAULT_THRESHOLD); setSample(SAMPLE); };

    return (
        <Page>
            <PageHeader
                title="Score tuning"
                description="A memory is used when its weighted score reaches the threshold. Try different weights here and see which of your memories would make the cut. Nothing on this page changes live behaviour."
                actions={<Button onClick={reset}><RotateCcw size={14} /> Reset</Button>}
            />

            <div className="grid gap-6 lg:grid-cols-2">
                <Card className="p-5">
                    <h2 className="text-base font-semibold">Weights</h2>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                        {Object.entries(WEIGHT_PRESETS).map(([id, p]) => (
                            <button key={id} onClick={() => choosePreset(id)} title={p.hint}
                                className={cx('rounded-md border px-2.5 py-1 text-sm', preset === id ? 'border-accent-text bg-accent-soft font-medium text-accent-text' : 'border-line text-muted hover:bg-sunken')}>
                                {p.label}
                            </button>
                        ))}
                    </div>

                    <div className="mt-5 space-y-4">
                        {SIGNALS.map((s) => (
                            <div key={s.key}>
                                <div className="mb-1.5 flex items-baseline justify-between">
                                    <span><span className={cx('text-sm font-medium', s.text)}>{s.label}</span> <span className="text-xs text-muted">{s.hint}</span></span>
                                    <span className="num text-sm font-semibold">{Math.round(weights[s.key] * 100)}%</span>
                                </div>
                                <Range value={weights[s.key]} onChange={(v) => setWeight(s.key, v)} label={`${s.label} weight`} />
                            </div>
                        ))}
                    </div>

                    {Math.abs(total - 1) > 0.005 && (
                        <div className="mt-4 flex items-center justify-between rounded-md bg-warn/10 px-3 py-2 text-sm text-warn">
                            <span>Weights add up to {Math.round(total * 100)}%, not 100%.</span>
                            <button onClick={normalise} className="font-medium underline">Rescale</button>
                        </div>
                    )}

                    <div className="mt-6 border-t border-line pt-4">
                        <div className="mb-1.5 flex items-baseline justify-between">
                            <span><span className="text-sm font-medium">Threshold</span> <span className="text-xs text-muted">Minimum score to be used</span></span>
                            <span className="num text-sm font-semibold">{threshold.toFixed(2)}</span>
                        </div>
                        <Range value={threshold} onChange={setThreshold} label="Threshold" />
                    </div>
                </Card>

                <Card className="p-5">
                    <div className="flex items-baseline justify-between">
                        <h2 className="text-base font-semibold">Try a memory</h2>
                        <span className="flex items-center gap-2">
                            <ScoreValue value={sampleScore} threshold={threshold} className="text-lg" />
                            <Badge tone={sampleScore >= threshold ? 'ok' : 'neutral'}>{sampleScore >= threshold ? 'used' : 'left out'}</Badge>
                        </span>
                    </div>
                    <p className="mt-1 text-sm text-muted">Set each signal for an imaginary memory.</p>
                    <ScoreBar memory={sample} weights={weights} threshold={threshold} className="mt-4" />
                    <SignalLegend className="mt-3" />
                    <div className="mt-5 space-y-4">
                        {SIGNALS.map((s) => (
                            <div key={s.key}>
                                <div className="mb-1.5 flex items-baseline justify-between">
                                    <span className={cx('text-sm font-medium', s.text)}>{s.label}</span>
                                    <span className="num text-sm">{sample[s.key].toFixed(2)}</span>
                                </div>
                                <Range value={sample[s.key]} onChange={(v) => setSample((m) => ({ ...m, [s.key]: v }))} label={`${s.label} value`} />
                            </div>
                        ))}
                    </div>
                </Card>
            </div>

            <Card className="mt-6">
                <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-line px-5 py-4">
                    <h2 className="text-base font-semibold">Your memories under these settings</h2>
                    {ranked.length > 0 && <span className="num text-sm text-muted">{kept} of {ranked.length} would be used</span>}
                </div>
                {ranked.length === 0 ? (
                    <Empty title="No memories to test against">Chat in the playground first, then come back.</Empty>
                ) : (
                    <ul className="divide-y divide-line">
                        {ranked.map((m) => (
                            <li key={m.id} className={cx('grid items-center gap-x-4 gap-y-1.5 px-5 py-3 sm:grid-cols-[1fr_180px_auto]', m.score < threshold && 'opacity-60')}>
                                <span className="min-w-0 truncate text-sm">{m.text}</span>
                                <ScoreBar memory={m} weights={weights} threshold={threshold} />
                                <ScoreValue value={m.score} threshold={threshold} className="text-right" />
                            </li>
                        ))}
                    </ul>
                )}
            </Card>
        </Page>
    );
}
