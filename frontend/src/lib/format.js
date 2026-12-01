export function timeAgo(iso) {
    if (!iso) return '—';
    const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (seconds < 60) return 'just now';
    const steps = [[3600, 60, 'min'], [86400, 3600, 'h'], [86400 * 30, 86400, 'd']];
    for (const [limit, unit, label] of steps) {
        if (seconds < limit) return `${Math.floor(seconds / unit)} ${label} ago`;
    }
    return new Date(iso).toLocaleDateString();
}

export function ms(value) {
    if (value == null) return '—';
    if (value >= 1000) return `${(value / 1000).toFixed(2)} s`;
    return value > 0 && value < 10 ? `${value.toFixed(1)} ms` : `${Math.round(value)} ms`;
}

export const pct = (value) => `${Math.round((value || 0) * 100)}%`;

export const compact = (n) => new Intl.NumberFormat('en', { notation: 'compact' }).format(n || 0);

/** The four score signals, in display order. Keys match the memory fields. */
export const SIGNALS = [
    { key: 'relevance', label: 'Relevance', hint: 'How closely it matches the query', bg: 'bg-sig-relevance', text: 'text-sig-relevance' },
    { key: 'recency', label: 'Recency', hint: 'How recently it was used', bg: 'bg-sig-recency', text: 'text-sig-recency' },
    { key: 'frequency', label: 'Frequency', hint: 'How often it has been used', bg: 'bg-sig-frequency', text: 'text-sig-frequency' },
    { key: 'feedback', label: 'Feedback', hint: 'Thumbs up / down from people', bg: 'bg-sig-feedback', text: 'text-sig-feedback' },
];

export const DEFAULT_WEIGHTS = { relevance: 0.4, recency: 0.25, frequency: 0.2, feedback: 0.15 };
export const DEFAULT_THRESHOLD = 0.42;

export const WEIGHT_PRESETS = {
    general: { label: 'General', hint: 'Balanced', weights: { relevance: 0.4, recency: 0.25, frequency: 0.2, feedback: 0.15 } },
    sales: { label: 'Sales', hint: 'Favours recent deal context', weights: { relevance: 0.35, recency: 0.3, frequency: 0.2, feedback: 0.15 } },
    customer_chatbot: { label: 'Customer chatbot', hint: 'Favours feedback', weights: { relevance: 0.45, recency: 0.2, frequency: 0.15, feedback: 0.2 } },
    education: { label: 'Education', hint: 'Favours repetition', weights: { relevance: 0.4, recency: 0.15, frequency: 0.3, feedback: 0.15 } },
    research: { label: 'Research', hint: 'Favours relevance', weights: { relevance: 0.5, recency: 0.15, frequency: 0.2, feedback: 0.15 } },
};

/** Convert the API's {relevance_weight: ...} shape to {relevance: ...}. */
export function fromApiWeights(w) {
    if (!w) return DEFAULT_WEIGHTS;
    return Object.fromEntries(SIGNALS.map((s) => [s.key, w[`${s.key}_weight`] ?? DEFAULT_WEIGHTS[s.key]]));
}

export function finalScore(mem, weights = DEFAULT_WEIGHTS) {
    return SIGNALS.reduce((sum, s) => sum + (Number(mem[s.key]) || 0) * (weights[s.key] || 0), 0);
}
