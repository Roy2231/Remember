import { cx } from '@/components/ui';

export default function Logo({ className, withName = true }) {
    return (
        <span className={cx('inline-flex items-center gap-2 font-semibold tracking-tight', className)}>
            <svg viewBox="0 0 32 32" className="h-6 w-6" aria-hidden="true">
                {/* A loop that comes back to where it started: something recalled. */}
                {/* Fixed colours, the same as public/favicon.svg, so the mark looks alike in both themes. */}
                <rect width="32" height="32" rx="9" fill="#fffc00" />
                <path d="M16 8a8 8 0 1 1-8 8" fill="none" stroke="#141400" strokeWidth="3.2" strokeLinecap="round" />
                <circle cx="10.3" cy="10.3" r="2.5" fill="#141400" />
            </svg>
            {withName && <span>Remember</span>}
        </span>
    );
}
