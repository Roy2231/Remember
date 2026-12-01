import { useState } from 'react';
import { ChevronDown, ThumbsDown, ThumbsUp, Trash2 } from 'lucide-react';
import { ScoreBar, ScoreValue, SignalValues } from '@/components/Score';
import { Switch, cx } from '@/components/ui';
import { DEFAULT_THRESHOLD, DEFAULT_WEIGHTS, finalScore, timeAgo } from '@/lib/format';

/**
 * One memory with its score. Pass the on* handlers to make it editable;
 * leave them out for a read-only card.
 */
export default function MemoryCard({ memory, weights = DEFAULT_WEIGHTS, threshold = DEFAULT_THRESHOLD, onToggle, onFeedback, onDelete }) {
    const [open, setOpen] = useState(false);
    const score = finalScore(memory, weights);
    const iconButton = 'rounded p-1.5 text-faint hover:bg-sunken hover:text-ink';

    return (
        <div className={cx('rounded-lg border border-line bg-surface p-3', memory.active === false && 'opacity-60')}>
            <div className="flex items-start gap-3">
                <p className="min-w-0 flex-1 text-sm leading-snug">{memory.text}</p>
                <ScoreValue value={score} threshold={threshold} />
            </div>
            <ScoreBar memory={memory} weights={weights} threshold={threshold} className="mt-2.5" />
            <div className="mt-2 flex items-center justify-between gap-2">
                <button onClick={() => setOpen(!open)} className="inline-flex items-center gap-1 text-xs text-muted hover:text-ink" aria-expanded={open}>
                    <ChevronDown size={13} className={cx('transition-transform', open && 'rotate-180')} />
                    used {memory.usage_count || 0}× · {timeAgo(memory.created_at)}
                    {memory.active === false && ' · off'}
                </button>
                {(onToggle || onFeedback || onDelete) && (
                    <div className="flex items-center gap-0.5">
                        {onFeedback && (
                            <>
                                <button className={iconButton} onClick={() => onFeedback(memory, 0.15)} aria-label="Good memory" title="Good memory"><ThumbsUp size={14} /></button>
                                <button className={iconButton} onClick={() => onFeedback(memory, -0.15)} aria-label="Bad memory" title="Bad memory"><ThumbsDown size={14} /></button>
                            </>
                        )}
                        {onDelete && <button className={cx(iconButton, 'hover:text-bad')} onClick={() => onDelete(memory)} aria-label="Delete memory" title="Delete"><Trash2 size={14} /></button>}
                        {onToggle && <span className="ml-1.5"><Switch checked={memory.active !== false} onChange={() => onToggle(memory)} label="Use this memory" /></span>}
                    </div>
                )}
            </div>
            {open && <div className="mt-3 border-t border-line pt-3"><SignalValues memory={memory} weights={weights} /></div>}
        </div>
    );
}
