import { useState, useMemo, useEffect, useCallback } from 'react';
import axios from 'axios';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Slider } from '@/components/ui/slider';
import { Sliders, RotateCcw, Save, Zap, Filter, ChevronDown, Database } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const PRESETS = {
    general:           { relevance: 0.40, recency: 0.25, frequency: 0.20, feedback: 0.15, threshold: 0.42 },
    sales:             { relevance: 0.35, recency: 0.30, frequency: 0.20, feedback: 0.15, threshold: 0.38 },
    customer_chatbot:  { relevance: 0.45, recency: 0.20, frequency: 0.15, feedback: 0.20, threshold: 0.40 },
    education:         { relevance: 0.40, recency: 0.15, frequency: 0.30, feedback: 0.15, threshold: 0.45 },
    research:          { relevance: 0.50, recency: 0.15, frequency: 0.20, feedback: 0.15, threshold: 0.50 },
};

const PRESET_LABELS = {
    general: 'General',
    sales: 'Sales',
    customer_chatbot: 'Customer Chatbot',
    education: 'Education',
    research: 'Research',
};

const WEIGHT_INFO = {
    relevance: { label: 'RELEVANCE', desc: 'How closely the memory matches the current query' },
    recency:   { label: 'RECENCY',   desc: 'How recently the memory was last used' },
    frequency: { label: 'FREQUENCY', desc: 'How often the memory has been accessed' },
    feedback:  { label: 'FEEDBACK',  desc: 'User thumbs-up/down rating on the memory' },
};

function WeightSlider({ wKey, weight, onChange }) {
    const info = WEIGHT_INFO[wKey];
    return (
        <div className="space-y-1.5">
            <div className="flex items-center justify-between">
                <div>
                    <span className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-400">{info.label}</span>
                    <span className="text-[9px] font-mono text-zinc-700 ml-2">{info.desc}</span>
                </div>
                <span className="text-sm font-mono font-medium text-yellow-400" data-testid={`sim-weight-${wKey}`}>{(weight * 100).toFixed(0)}%</span>
            </div>
            <Slider value={[weight]} onValueChange={([v]) => onChange(wKey, v)} min={0} max={1} step={0.01} className="w-full" data-testid={`sim-weight-slider-${wKey}`} />
        </div>
    );
}

function MemoryScoreCard({ label, value, onChange, weightPct }) {
    const color = value >= 0.6 ? 'text-green-400' : value >= 0.3 ? 'text-yellow-400' : 'text-red-400';
    return (
        <div className="bg-zinc-950 border border-zinc-800 p-3">
            <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] tracking-[0.12em] uppercase font-semibold text-zinc-500">{label}</span>
                <div className="flex items-center gap-2">
                    <span className="text-[8px] font-mono text-zinc-700">x{(weightPct * 100).toFixed(0)}%</span>
                    <span className={`text-sm font-mono font-medium ${color}`}>{value.toFixed(2)}</span>
                </div>
            </div>
            <Slider value={[value]} onValueChange={([v]) => onChange(v)} min={0} max={1} step={0.01} className="w-full" />
        </div>
    );
}

function MemoryTestRow({ mem, weights, threshold }) {
    const score = (
        mem.relevance * weights.relevance +
        mem.recency * weights.recency +
        mem.frequency * weights.frequency +
        mem.feedback * weights.feedback
    );
    const passes = score >= threshold;
    return (
        <div className={`flex items-center gap-3 px-3 py-2 border-b border-zinc-800/50 ${passes ? '' : 'opacity-50'}`}>
            <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${passes ? 'bg-green-400' : 'bg-red-400'}`} />
            <p className="text-xs text-zinc-300 flex-1 truncate">{mem.text}</p>
            <span className={`text-[10px] font-mono ${passes ? 'text-green-400' : 'text-red-400'}`}>{score.toFixed(3)}</span>
            <Badge variant="outline" className={`text-[8px] px-1 py-0 rounded-sm font-mono ${passes ? 'border-green-400/30 text-green-400' : 'border-red-400/30 text-red-400'}`}>
                {passes ? 'PASS' : 'SKIP'}
            </Badge>
        </div>
    );
}

export default function DashboardSimulator() {
    const [preset, setPreset] = useState('general');
    const [weights, setWeights] = useState({ ...PRESETS.general });
    const [threshold, setThreshold] = useState(0.42);
    const [memValues, setMemValues] = useState({ relevance: 0.70, recency: 0.50, frequency: 0.30, feedback: 0.60 });
    const [memories, setMemories] = useState([]);

    // Fetch real memories to test against
    const fetchMemories = useCallback(async () => {
        try { const res = await axios.get(`${API}/memories`); setMemories(res.data.slice(0, 20)); } catch (e) { console.error(e); }
    }, []);
    useEffect(() => { fetchMemories(); }, [fetchMemories]);

    const loadPreset = (key) => {
        setPreset(key);
        const p = PRESETS[key] || PRESETS.general;
        setWeights({ relevance: p.relevance, recency: p.recency, frequency: p.frequency, feedback: p.feedback });
        setThreshold(p.threshold);
    };

    const updateWeight = (key, val) => {
        setWeights(prev => ({ ...prev, [key]: val }));
        setPreset('custom');
    };

    // Calculate simulated score
    const simScore = useMemo(() => {
        return memValues.relevance * weights.relevance +
               memValues.recency * weights.recency +
               memValues.frequency * weights.frequency +
               memValues.feedback * weights.feedback;
    }, [memValues, weights]);

    const simPasses = simScore >= threshold;

    // Normalize weights to show effective %
    const totalWeight = weights.relevance + weights.recency + weights.frequency + weights.feedback;

    // Count how many real memories pass with current config
    const passCount = useMemo(() => {
        return memories.filter(m => {
            const s = m.relevance * weights.relevance + m.recency * weights.recency + m.frequency * weights.frequency + m.feedback * weights.feedback;
            return s >= threshold;
        }).length;
    }, [memories, weights, threshold]);

    return (
        <ScrollArea className="h-full" data-testid="dashboard-simulator">
            <div className="max-w-5xl mx-auto p-6">
                <div className="flex items-center justify-between mb-6">
                    <div>
                        <div className="flex items-center gap-2 mb-1">
                            <Sliders size={16} className="text-yellow-400" />
                            <h2 className="text-sm font-heading font-medium text-zinc-200">Scoring Simulator</h2>
                        </div>
                        <p className="text-xs text-zinc-500">Configure how memories are scored for your agent. Adjust weights, threshold, and test against real data.</p>
                    </div>
                </div>

                <div className="flex gap-6">
                    {/* Left: Configuration */}
                    <div className="w-[420px] shrink-0 space-y-5">

                        {/* Agent category presets */}
                        <div>
                            <p className="text-[8px] font-mono uppercase tracking-[0.2em] text-zinc-600 mb-2">Agent Category Preset</p>
                            <div className="flex flex-wrap gap-1">
                                {Object.entries(PRESET_LABELS).map(([k, label]) => (
                                    <button key={k} onClick={() => loadPreset(k)}
                                        className={`text-[10px] px-2.5 py-1 border font-mono transition-colors ${
                                            preset === k ? 'border-yellow-400 text-yellow-400 bg-yellow-400/10' : 'border-zinc-800 text-zinc-500 hover:border-zinc-600'
                                        }`}
                                        data-testid={`sim-preset-${k}`}>
                                        {label}
                                    </button>
                                ))}
                                {preset === 'custom' && (
                                    <span className="text-[10px] px-2.5 py-1 border border-yellow-400/30 text-yellow-400/60 font-mono">Custom</span>
                                )}
                            </div>
                        </div>

                        {/* Weight sliders */}
                        <div className="space-y-4">
                            <div className="flex items-center justify-between">
                                <p className="text-[8px] font-mono uppercase tracking-[0.2em] text-zinc-600">Scoring Weights</p>
                                <span className={`text-[9px] font-mono ${Math.abs(totalWeight - 1) < 0.01 ? 'text-zinc-600' : 'text-yellow-400'}`}>
                                    total: {(totalWeight * 100).toFixed(0)}%
                                </span>
                            </div>
                            {Object.keys(WEIGHT_INFO).map(k => (
                                <WeightSlider key={k} wKey={k} weight={weights[k]} onChange={updateWeight} />
                            ))}
                        </div>

                        {/* Threshold */}
                        <div>
                            <div className="flex items-center justify-between mb-2">
                                <div className="flex items-center gap-1.5">
                                    <Filter size={11} className="text-zinc-600" />
                                    <p className="text-[8px] font-mono uppercase tracking-[0.2em] text-zinc-600">Threshold</p>
                                </div>
                                <span className="text-sm font-mono font-medium text-yellow-400" data-testid="sim-threshold-value">{threshold.toFixed(2)}</span>
                            </div>
                            <Slider value={[threshold]} onValueChange={([v]) => { setThreshold(v); setPreset('custom'); }}
                                min={0} max={1} step={0.01} className="w-full" data-testid="sim-threshold-slider" />
                            <p className="text-[9px] text-zinc-700 mt-1">Memories scoring below this are filtered out</p>
                        </div>

                        {/* Reset */}
                        <button onClick={() => loadPreset('general')} className="flex items-center gap-1.5 text-[10px] text-zinc-600 hover:text-zinc-400 transition-colors" data-testid="sim-reset">
                            <RotateCcw size={10} />Reset to General
                        </button>
                    </div>

                    {/* Right: Test panel */}
                    <div className="flex-1 min-w-0 space-y-5">

                        {/* Single memory simulator */}
                        <div className="border border-zinc-800 bg-zinc-950">
                            <div className="px-4 py-2.5 border-b border-zinc-800 flex items-center justify-between">
                                <div className="flex items-center gap-1.5">
                                    <Zap size={12} className="text-yellow-400" />
                                    <span className="text-xs font-medium text-zinc-300">Test a Memory</span>
                                </div>
                                <Badge variant="outline" className={`text-[10px] px-2 py-0.5 font-mono rounded-sm ${simPasses ? 'border-green-400/30 text-green-400 bg-green-400/5' : 'border-red-400/30 text-red-400 bg-red-400/5'}`}
                                    data-testid="sim-result-badge">
                                    {simPasses ? 'PASS' : 'FILTERED'}
                                </Badge>
                            </div>
                            <div className="p-4 space-y-3">
                                <div className="grid grid-cols-2 gap-2">
                                    {Object.keys(WEIGHT_INFO).map(k => (
                                        <MemoryScoreCard key={k} label={k} value={memValues[k]}
                                            onChange={(v) => setMemValues(prev => ({ ...prev, [k]: v }))}
                                            weightPct={weights[k]} />
                                    ))}
                                </div>

                                {/* Score result */}
                                <div className="border border-zinc-800 p-3 bg-black">
                                    <div className="relative h-3 bg-zinc-900 overflow-visible">
                                        <div className={`h-full transition-all duration-200 ${simPasses ? 'bg-green-500/50' : 'bg-red-500/30'}`}
                                            style={{ width: `${Math.min(simScore * 100, 100)}%` }} />
                                        <div className="absolute top-[-4px] bottom-[-4px] w-0.5 bg-yellow-400" style={{ left: `${threshold * 100}%` }} />
                                    </div>
                                    <div className="flex items-center justify-between mt-2">
                                        <span className="text-xl font-mono font-medium text-zinc-100" data-testid="sim-final-score">{simScore.toFixed(4)}</span>
                                        <span className="text-[9px] font-mono text-yellow-400/50">threshold: {threshold.toFixed(2)}</span>
                                    </div>
                                    <div className="mt-2 px-2 py-1.5 bg-zinc-950 border border-zinc-800 text-[9px] font-mono text-zinc-600 leading-relaxed">
                                        ({memValues.relevance.toFixed(2)} x {weights.relevance.toFixed(2)}) + ({memValues.recency.toFixed(2)} x {weights.recency.toFixed(2)}) + ({memValues.frequency.toFixed(2)} x {weights.frequency.toFixed(2)}) + ({memValues.feedback.toFixed(2)} x {weights.feedback.toFixed(2)}) = <span className="text-zinc-300">{simScore.toFixed(4)}</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Test against real memories */}
                        {memories.length > 0 && (
                            <div className="border border-zinc-800 bg-zinc-950">
                                <div className="px-4 py-2.5 border-b border-zinc-800 flex items-center justify-between">
                                    <div className="flex items-center gap-1.5">
                                        <Database size={12} className="text-zinc-500" />
                                        <span className="text-xs font-medium text-zinc-300">Real Memory Test</span>
                                    </div>
                                    <span className="text-[10px] font-mono text-zinc-500">
                                        <span className="text-green-400">{passCount}</span>/{memories.length} would pass
                                    </span>
                                </div>
                                <div className="max-h-[280px] overflow-y-auto">
                                    {memories.map(m => (
                                        <MemoryTestRow key={m.id} mem={m} weights={weights} threshold={threshold} />
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </ScrollArea>
    );
}
