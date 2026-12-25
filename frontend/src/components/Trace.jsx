import { useState } from 'react';
import { ChevronRight } from 'lucide-react';
import { Badge, cx } from '@/components/ui';
import { ms } from '@/lib/format';

function Rows({ items, render, empty }) {
    if (!items?.length) return <p className="text-sm text-muted">{empty}</p>;
    return <ul className="space-y-1.5">{items.map((item, i) => <li key={item.id || i} className="text-sm">{render(item)}</li>)}</ul>;
}

const modelName = (m) => (!m || m === 'default' ? 'the default model' : m);

const Num = ({ children }) => <span className="num text-xs text-muted">{children}</span>;

/** Plain-language summary and expandable detail for each stage of the pipeline. */
const STAGES = {
    input: {
        summary: () => 'The message that started this turn',
        detail: (d) => <p className="text-sm">{d.message || d.query || '—'}</p>,
    },
    retrieval: {
        summary: (d) => `Found ${d.candidates_found ?? 0} candidate memories`,
        detail: (d) => <Rows items={d.memories} empty="Nothing stored matched this scope yet." render={(m) => <span className="flex justify-between gap-3"><span>{m.text}</span><Num>overlap {Number(m.similarity || 0).toFixed(2)}</Num></span>} />,
    },
    scorer: {
        summary: (d) => `Scored ${d.memories_scored ?? 0} for relevance with ${modelName(d.model)}`,
        detail: (d) => <Rows items={d.scores} empty="Nothing to score." render={(m) => (
            <span>
                <span className="flex justify-between gap-3"><span>{m.text}</span><Num>{Number(m.relevance || 0).toFixed(2)}</Num></span>
                {m.reason && <span className="block text-xs text-muted">{m.reason}</span>}
            </span>
        )} />,
    },
    filter: {
        summary: (d) => `Kept ${d.passed ?? 0}, left out ${d.filtered_out ?? 0} (threshold ${d.threshold})`,
        detail: (d) => (
            <div className="space-y-3">
                <Rows items={d.passed_memories} empty="No memory scored high enough to be used." render={(m) => <span className="flex justify-between gap-3"><span><Badge tone="ok">kept</Badge> {m.text}</span><Num>{m.score}</Num></span>} />
                {d.discarded_memories?.length > 0 && <Rows items={d.discarded_memories} render={(m) => <span className="flex justify-between gap-3 text-muted"><span><Badge>left out</Badge> {m.text}</span><Num>{m.score}</Num></span>} />}
            </div>
        ),
    },
    response: {
        summary: (d) => `Replied using ${d.context_memories ?? 0} memories`,
        detail: (d) => <p className="text-sm text-muted">{d.response_preview}{d.response_length > 120 ? '…' : ''}</p>,
    },
    extraction: {
        summary: (d) => `Found ${d.extracted_count ?? 0} new facts with ${modelName(d.model)}`,
        detail: (d) => <Rows items={(d.memories || []).map((text) => ({ text }))} empty="Nothing worth remembering in this turn." render={(m) => m.text} />,
    },
    storage: {
        summary: (d) => `Stored ${d.stored_count ?? 0} new memories`,
        detail: (d) => <Rows items={d.memories} empty="Nothing new was stored (duplicates are skipped)." render={(m) => m.text} />,
    },
};

function Stage({ node, slowest, last }) {
    const [open, setOpen] = useState(false);
    const stage = STAGES[node.type] || { summary: () => '', detail: (d) => <pre className="overflow-x-auto text-xs">{JSON.stringify(d, null, 2)}</pre> };
    const data = node.data || {};
    return (
        <li className="relative pl-6">
            {!last && <span className="absolute left-[5px] top-4 h-full w-px bg-line" />}
            <span className="absolute left-0 top-1.5 h-[11px] w-[11px] rounded-full border-2 border-accent-text bg-surface" />
            <button onClick={() => setOpen(!open)} className="group flex w-full items-start gap-2 pb-4 text-left" aria-expanded={open}>
                <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1 text-sm font-medium">
                        {node.label}
                        <ChevronRight size={13} className={cx('text-faint transition-transform group-hover:text-ink', open && 'rotate-90')} />
                    </span>
                    <span className="block text-sm text-muted">{stage.summary(data)}</span>
                </span>
                {node.duration_ms > 0 && <span className={cx('num shrink-0 text-xs', slowest ? 'font-semibold text-warn' : 'text-faint')}>{ms(node.duration_ms)}</span>}
            </button>
            {open && <div className="-mt-2 mb-4 rounded-md bg-sunken p-3">{stage.detail(data)}</div>}
        </li>
    );
}

export default function Trace({ execution }) {
    const nodes = execution?.nodes || [];
    const slowest = nodes.reduce((best, n) => (n.duration_ms > (best?.duration_ms || 0) ? n : best), null);
    return (
        <div>
            <div className="mb-4 flex items-baseline justify-between">
                <span className="label">Pipeline trace</span>
                <span className="num text-xs text-muted">total {ms(execution.total_duration_ms)}</span>
            </div>
            <ol>
                {nodes.map((node, i) => <Stage key={node.id} node={node} slowest={slowest?.id === node.id} last={i === nodes.length - 1} />)}
            </ol>
        </div>
    );
}
