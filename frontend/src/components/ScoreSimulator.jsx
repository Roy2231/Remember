import { useState, useMemo } from 'react';
import { Sliders } from 'lucide-react';
import { Slider } from '@/components/ui/slider';
import { Badge } from '@/components/ui/badge';

const WEIGHTS = { relevance: 0.4, recency: 0.25, frequency: 0.2, feedback: 0.15 };
const THRESHOLD = 0.42;

const sliderConfig = [
    { key: 'relevance', label: 'RELEVANCE', color: 'text-blue-400', weight: '40%' },
    { key: 'recency', label: 'RECENCY', color: 'text-emerald-400', weight: '25%' },
    { key: 'frequency', label: 'FREQUENCY', color: 'text-violet-400', weight: '20%' },
    { key: 'feedback', label: 'FEEDBACK', color: 'text-amber-400', weight: '15%' },
];

export default function ScoreSimulator() {
    const [values, setValues] = useState({
        relevance: 0.7,
        recency: 0.5,
        frequency: 0.3,
        feedback: 0.6,
    });

    const finalScore = useMemo(() => {
        return Object.entries(WEIGHTS).reduce((sum, [key, w]) => sum + (values[key] * w), 0);
    }, [values]);

    const passes = finalScore >= THRESHOLD;

    return (
        <div className="flex flex-col h-full" data-testid="score-simulator">
            {/* Header */}
            <div className="px-3 py-2 border-b border-zinc-800">
                <div className="flex items-center gap-1.5">
                    <Sliders size={13} className="text-zinc-500" />
                    <span className="text-xs font-semibold text-zinc-300 font-heading">Score Simulator</span>
                </div>
                <p className="text-[10px] text-zinc-600 mt-0.5">Adjust weights to simulate memory scoring</p>
            </div>

            <div className="p-4 space-y-5 flex-1">
                {/* Sliders */}
                {sliderConfig.map(({ key, label, color, weight }) => (
                    <div key={key} className="space-y-2">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <span className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500">{label}</span>
                                <span className="text-[9px] font-mono text-zinc-700">w:{weight}</span>
                            </div>
                            <span className={`text-xs font-mono font-medium ${color}`} data-testid={`simulator-value-${key}`}>
                                {values[key].toFixed(2)}
                            </span>
                        </div>
                        <Slider
                            value={[values[key]]}
                            onValueChange={([v]) => setValues(prev => ({ ...prev, [key]: v }))}
                            min={0}
                            max={1}
                            step={0.01}
                            className="w-full"
                            data-testid={`memory-slider-${key}`}
                        />
                    </div>
                ))}

                {/* Result */}
                <div className="border border-zinc-800 rounded-md p-3 mt-4">
                    <div className="flex items-center justify-between mb-3">
                        <span className="text-[10px] tracking-[0.15em] uppercase font-semibold text-zinc-500">FINAL SCORE</span>
                        <Badge
                            variant="outline"
                            className={`text-xs font-mono px-2 py-0.5 ${passes ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400' : 'border-red-500/30 bg-red-500/10 text-red-400'}`}
                            data-testid="simulator-result-badge"
                        >
                            {passes ? 'PASS' : 'FILTERED'}
                        </Badge>
                    </div>

                    {/* Score bar with threshold marker */}
                    <div className="relative h-3 bg-zinc-800 rounded-full overflow-visible">
                        <div
                            className={`h-full rounded-full transition-all duration-300 ${passes ? 'bg-emerald-500/60' : 'bg-red-500/40'}`}
                            style={{ width: `${Math.min(finalScore * 100, 100)}%` }}
                        />
                        {/* Threshold marker */}
                        <div
                            className="absolute top-[-4px] bottom-[-4px] w-0.5 bg-amber-400"
                            style={{ left: `${THRESHOLD * 100}%` }}
                            data-testid="memory-slider-threshold"
                        />
                    </div>
                    <div className="flex items-center justify-between mt-2">
                        <span className="text-lg font-mono font-semibold text-zinc-200" data-testid="simulator-final-score">
                            {finalScore.toFixed(4)}
                        </span>
                        <span className="text-[9px] font-mono text-amber-400/60">threshold: {THRESHOLD}</span>
                    </div>

                    {/* Formula */}
                    <div className="mt-3 p-2 bg-zinc-950 rounded text-[9px] font-mono text-zinc-600 leading-relaxed">
                        ({values.relevance.toFixed(2)} x 0.4) + ({values.recency.toFixed(2)} x 0.25) + ({values.frequency.toFixed(2)} x 0.2) + ({values.feedback.toFixed(2)} x 0.15) = {finalScore.toFixed(4)}
                    </div>
                </div>
            </div>
        </div>
    );
}
