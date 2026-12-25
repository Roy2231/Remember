import { useState } from 'react';
import { Check, Copy, Loader2 } from 'lucide-react';

export const cx = (...parts) => parts.filter(Boolean).join(' ');

const BUTTON_VARIANTS = {
    primary: 'bg-accent text-accent-fg hover:opacity-90',
    secondary: 'bg-surface text-ink border border-line hover:bg-sunken',
    ghost: 'text-muted hover:text-ink hover:bg-sunken',
    danger: 'text-bad border border-line hover:bg-bad/10',
};
const BUTTON_SIZES = { sm: 'h-8 px-3 text-sm', md: 'h-9 px-4 text-sm', icon: 'h-8 w-8' };

export function Button({ variant = 'secondary', size = 'md', loading, className, children, disabled, ...props }) {
    return (
        <button
            className={cx(
                'inline-flex shrink-0 items-center justify-center gap-2 rounded-md font-medium transition-colors',
                'disabled:cursor-not-allowed disabled:opacity-50',
                BUTTON_VARIANTS[variant], BUTTON_SIZES[size], className,
            )}
            disabled={disabled || loading}
            {...props}
        >
            {loading && <Loader2 size={14} className="animate-spin" />}
            {children}
        </button>
    );
}

const FIELD = 'w-full rounded-md border border-line bg-surface px-3 text-sm text-ink placeholder:text-faint focus:border-accent-text focus:outline-none focus:ring-2 focus:ring-accent/20';

export function Input({ className, ...props }) {
    return <input className={cx(FIELD, 'h-9', className)} {...props} />;
}

export function Textarea({ className, ...props }) {
    return <textarea className={cx(FIELD, 'py-2 leading-relaxed', className)} {...props} />;
}

export function Field({ label, hint, children }) {
    return (
        <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-ink">{label}</span>
            {children}
            {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
        </label>
    );
}

export function Card({ className, children, ...props }) {
    return <div className={cx('rounded-lg border border-line bg-surface shadow-card', className)} {...props}>{children}</div>;
}

const BADGE_TONES = {
    neutral: 'bg-sunken text-muted',
    accent: 'bg-accent-soft text-accent-text',
    ok: 'bg-ok/10 text-ok',
    warn: 'bg-warn/10 text-warn',
    bad: 'bg-bad/10 text-bad',
};

export function Badge({ tone = 'neutral', className, children }) {
    return <span className={cx('inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs font-medium', BADGE_TONES[tone], className)}>{children}</span>;
}

export function PageHeader({ title, description, actions }) {
    return (
        <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
                <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
                {description && <p className="mt-1 max-w-2xl text-sm text-muted">{description}</p>}
            </div>
            {actions && <div className="flex items-center gap-2">{actions}</div>}
        </header>
    );
}

/** Standard scrolling page body with a readable max width. */
export function Page({ children, wide }) {
    return (
        <div className="h-full overflow-y-auto">
            <div className={cx('mx-auto px-5 py-7 sm:px-8', wide ? 'max-w-7xl' : 'max-w-5xl')}>{children}</div>
        </div>
    );
}

export function Stat({ label, value, hint }) {
    return (
        <Card className="p-4">
            <div className="label">{label}</div>
            <div className="num mt-2 text-2xl font-semibold tracking-tight">{value}</div>
            {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
        </Card>
    );
}

export function Empty({ icon: Icon, title, children, action }) {
    return (
        <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
            {Icon && <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-sunken text-faint"><Icon size={18} /></div>}
            <div className="text-sm font-medium">{title}</div>
            {children && <p className="mt-1 max-w-sm text-sm text-muted">{children}</p>}
            {action && <div className="mt-4">{action}</div>}
        </div>
    );
}

export function Spinner({ className }) {
    return <Loader2 size={16} className={cx('animate-spin text-faint', className)} />;
}

export function Loading() {
    return <div className="flex justify-center py-12"><Spinner /></div>;
}

export function ErrorNote({ children }) {
    if (!children) return null;
    return <div role="alert" className="rounded-md border border-bad/30 bg-bad/10 px-3 py-2 text-sm text-bad">{children}</div>;
}

export function useCopy() {
    const [copied, setCopied] = useState(false);
    const copy = async (text) => {
        try {
            await navigator.clipboard.writeText(text);
        } catch {
            // Clipboard API is unavailable on plain http; fall back to a hidden textarea.
            const el = document.createElement('textarea');
            el.value = text;
            document.body.appendChild(el);
            el.select();
            document.execCommand('copy');
            el.remove();
        }
        setCopied(true);
        setTimeout(() => setCopied(false), 1600);
    };
    return [copied, copy];
}

export function CopyButton({ text, label = 'Copy', className }) {
    const [copied, copy] = useCopy();
    return (
        <button
            type="button"
            onClick={() => copy(text)}
            className={cx('inline-flex items-center gap-1.5 rounded px-2 py-1 text-xs font-medium text-muted hover:bg-sunken hover:text-ink', className)}
            aria-label={label}
        >
            {copied ? <Check size={13} className="text-ok" /> : <Copy size={13} />}
            {copied ? 'Copied' : label}
        </button>
    );
}

export function CodeBlock({ code, title }) {
    return (
        <div className="overflow-hidden rounded-lg border border-line bg-sunken">
            <div className="flex items-center justify-between border-b border-line px-3 py-1.5">
                <span className="font-mono text-xs text-muted">{title || ' '}</span>
                <CopyButton text={code} />
            </div>
            <pre className="overflow-x-auto p-3 text-[13px] leading-relaxed text-ink"><code>{code}</code></pre>
        </div>
    );
}

export function Tabs({ tabs, value, onChange, className }) {
    return (
        <div role="tablist" className={cx('flex gap-1 border-b border-line', className)}>
            {tabs.map((tab) => (
                <button
                    key={tab.id}
                    role="tab"
                    aria-selected={value === tab.id}
                    onClick={() => onChange(tab.id)}
                    className={cx(
                        '-mb-px flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium transition-colors',
                        value === tab.id ? 'border-accent-text text-ink' : 'border-transparent text-muted hover:text-ink',
                    )}
                >
                    {tab.label}
                    {tab.count != null && <span className="num rounded bg-sunken px-1.5 text-xs text-muted">{tab.count}</span>}
                </button>
            ))}
        </div>
    );
}

export function Switch({ checked, onChange, label }) {
    return (
        <button
            type="button"
            role="switch"
            aria-checked={checked}
            aria-label={label}
            onClick={() => onChange(!checked)}
            className={cx('relative h-5 w-9 shrink-0 rounded-full transition-colors', checked ? 'bg-accent' : 'bg-line')}
        >
            <span className={cx('absolute top-0.5 h-4 w-4 rounded-full bg-surface shadow transition-all', checked ? 'left-[18px]' : 'left-0.5')} />
        </button>
    );
}

export function Range({ value, onChange, min = 0, max = 1, step = 0.01, label }) {
    return (
        <input
            type="range"
            className="range"
            aria-label={label}
            min={min}
            max={max}
            step={step}
            value={value}
            onChange={(e) => onChange(Number(e.target.value))}
        />
    );
}

/** A horizontal bar for comparing a value against a maximum. */
export function Bar({ value, max = 1, className = 'bg-accent' }) {
    const width = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
    return (
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-line">
            <div className={cx('h-full rounded-full', className)} style={{ width: `${width}%` }} />
        </div>
    );
}
