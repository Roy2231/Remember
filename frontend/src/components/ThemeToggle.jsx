import { useState } from 'react';
import { Monitor, Moon, Sun } from 'lucide-react';
import { cx } from '@/components/ui';

const OPTIONS = [
    { id: 'light', icon: Sun, label: 'Light theme' },
    { id: 'system', icon: Monitor, label: 'Match system theme' },
    { id: 'dark', icon: Moon, label: 'Dark theme' },
];

export default function ThemeToggle({ className }) {
    const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'system');

    const choose = (id) => {
        setTheme(id);
        if (id === 'system') {
            localStorage.removeItem('theme');
            delete document.documentElement.dataset.theme;
        } else {
            localStorage.setItem('theme', id);
            document.documentElement.dataset.theme = id;
        }
    };

    return (
        <div className={cx('inline-flex rounded-md border border-line p-0.5', className)} role="group" aria-label="Theme">
            {OPTIONS.map(({ id, icon: Icon, label }) => (
                <button
                    key={id}
                    type="button"
                    onClick={() => choose(id)}
                    aria-label={label}
                    aria-pressed={theme === id}
                    title={label}
                    className={cx('flex h-6 w-7 items-center justify-center rounded', theme === id ? 'bg-sunken text-ink' : 'text-faint hover:text-ink')}
                >
                    <Icon size={13} />
                </button>
            ))}
        </div>
    );
}
