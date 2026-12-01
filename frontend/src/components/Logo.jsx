import { cx } from '@/components/ui';

export default function Logo({ className, withName = true }) {
    return (
        <span className={cx('inline-flex items-center gap-2 font-semibold tracking-tight', className)}>
            <svg viewBox="0 0 32 32" className="h-6 w-6" aria-hidden="true">
                <rect width="32" height="32" rx="8" className="fill-accent" />
                <path d="M10 23V9h7a4.5 4.5 0 0 1 1.2 8.84L22 23h-3.4l-3.4-4.8H13V23zm3-7.6h3.7a1.8 1.8 0 0 0 0-3.6H13z" className="fill-accent-fg" />
            </svg>
            {withName && <span>Remember</span>}
        </span>
    );
}
