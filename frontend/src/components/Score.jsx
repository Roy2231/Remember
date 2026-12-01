import { cx } from '@/components/ui';
import { DEFAULT_THRESHOLD, DEFAULT_WEIGHTS, SIGNALS, finalScore } from '@/lib/format';

/**
 * The app's one way of showing a memory's score: a stacked bar where each
 * segment is one signal's weighted contribution, with a tick at the threshold
 * the total has to reach for the memory to be used.
 */
export function ScoreBar({ memory, weights = DEFAULT_WEIGHTS, threshold = DEFAULT_THRESHOLD, className }) {
    const total = finalScore(memory, weights);
    return (
        <div
            className={cx('relative h-2 w-full rounded-full bg-line', className)}
            role="img"
            aria-label={`Score ${total.toFixed(2)}, threshold ${threshold.toFixed(2)}`}
        >
            <div className="flex h-full overflow-hidden rounded-full">
                {SIGNALS.map((s) => (
                    <div
                        key={s.key}
                        className={s.bg}
                        style={{ width: `${Math.min(100, (Number(memory[s.key]) || 0) * (weights[s.key] || 0) * 100)}%` }}
                        title={`${s.label}: ${(Number(memory[s.key]) || 0).toFixed(2)} × ${Math.round((weights[s.key] || 0) * 100)}%`}
                    />
                ))}
            </div>
            <div className="absolute -top-1 h-4 w-0.5 rounded bg-ink" style={{ left: `${Math.min(100, threshold * 100)}%` }} title={`Threshold ${threshold.toFixed(2)}`} />
        </div>
    );
}

/** Colour key for the score bar. */
export function SignalLegend({ className }) {
    return (
        <div className={cx('flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted', className)}>
            {SIGNALS.map((s) => (
                <span key={s.key} className="inline-flex items-center gap-1.5">
                    <span className={cx('h-2 w-2 rounded-sm', s.bg)} />
                    {s.label}
                </span>
            ))}
            <span className="inline-flex items-center gap-1.5">
                <span className="h-3 w-0.5 rounded bg-ink" />
                Threshold
            </span>
        </div>
    );
}

/** Per-signal raw values, for when someone wants the numbers behind the bar. */
export function SignalValues({ memory, weights = DEFAULT_WEIGHTS }) {
    return (
        <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs sm:grid-cols-4">
            {SIGNALS.map((s) => (
                <div key={s.key} className="flex items-baseline justify-between gap-2">
                    <dt className={cx('font-medium', s.text)}>{s.label}</dt>
                    <dd className="num text-muted">
                        {(Number(memory[s.key]) || 0).toFixed(2)}
                        <span className="text-faint"> ×{Math.round((weights[s.key] || 0) * 100)}%</span>
                    </dd>
                </div>
            ))}
        </dl>
    );
}

export function ScoreValue({ value, threshold = DEFAULT_THRESHOLD, className }) {
    return <span className={cx('num text-sm font-semibold', value >= threshold ? 'text-ok' : 'text-faint', className)}>{value.toFixed(2)}</span>;
}
