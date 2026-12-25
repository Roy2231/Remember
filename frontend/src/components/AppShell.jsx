import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
    Bot, BookOpen, Cpu, FlaskConical, Gauge, KeyRound, LayoutDashboard, LogOut, Menu, SlidersHorizontal, Upload, Users, X,
} from 'lucide-react';
import { useAuth } from '@/lib/auth';
import Logo from '@/components/Logo';
import ThemeToggle from '@/components/ThemeToggle';
import { cx } from '@/components/ui';

const NAV = [
    { heading: null, items: [
        { to: '/overview', label: 'Overview', icon: LayoutDashboard },
        { to: '/playground', label: 'Playground', icon: FlaskConical },
    ] },
    { heading: 'Build', items: [
        { to: '/agents', label: 'Agents', icon: Bot },
        { to: '/keys', label: 'API keys', icon: KeyRound },
        { to: '/users', label: 'End users', icon: Users },
        { to: '/model', label: 'Model & account', icon: Cpu },
    ] },
    { heading: 'Quality', items: [
        { to: '/tuning', label: 'Score tuning', icon: SlidersHorizontal },
        { to: '/evaluation', label: 'Evaluation', icon: Gauge },
    ] },
    { heading: 'Connect', items: [
        { to: '/import', label: 'Import data', icon: Upload },
        { to: '/integrations', label: 'Integrations', icon: BookOpen },
    ] },
];

function Sidebar({ onNavigate }) {
    const { user, logout } = useAuth();
    return (
        <div className="flex h-full w-60 flex-col border-r border-line bg-surface">
            <div className="flex h-14 items-center px-4"><Logo /></div>
            <nav className="flex-1 space-y-5 overflow-y-auto px-2 py-2" aria-label="Main">
                {NAV.map((group, i) => (
                    <div key={i}>
                        {group.heading && <div className="label mb-1 px-2">{group.heading}</div>}
                        <ul className="space-y-0.5">
                            {group.items.map(({ to, label, icon: Icon }) => (
                                <li key={to}>
                                    <NavLink
                                        to={to}
                                        onClick={onNavigate}
                                        className={({ isActive }) => cx(
                                            'flex items-center gap-2.5 rounded-md px-2 py-1.5 text-sm transition-colors',
                                            isActive ? 'bg-accent-soft font-medium text-accent-text' : 'text-muted hover:bg-sunken hover:text-ink',
                                        )}
                                    >
                                        <Icon size={16} />
                                        {label}
                                    </NavLink>
                                </li>
                            ))}
                        </ul>
                    </div>
                ))}
            </nav>
            <div className="border-t border-line p-3">
                <div className="flex items-center justify-between">
                    <span className="text-xs text-muted">Theme</span>
                    <ThemeToggle />
                </div>
                {user && (
                    <div className="mt-3 flex items-center justify-between gap-2">
                        <div className="flex min-w-0 items-center gap-2">
                            {user.avatar_url && <img src={user.avatar_url} alt="" className="h-6 w-6 rounded-full" />}
                            <div className="truncate text-sm font-medium">{user.name || user.login}</div>
                        </div>
                        <button
                            onClick={async () => { await logout(); window.location.assign('/'); }}
                            className="rounded-md p-2 text-muted hover:bg-sunken hover:text-ink"
                            aria-label="Sign out"
                            title="Sign out"
                        >
                            <LogOut size={16} />
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}

export default function AppShell() {
    const [open, setOpen] = useState(false);
    const location = useLocation();
    useEffect(() => setOpen(false), [location.pathname]);

    return (
        <div className="flex h-screen overflow-hidden">
            <aside className="hidden md:block"><Sidebar /></aside>

            {open && (
                <div className="fixed inset-0 z-40 md:hidden">
                    <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
                    <div className="relative h-full w-60"><Sidebar onNavigate={() => setOpen(false)} /></div>
                </div>
            )}

            <div className="flex min-w-0 flex-1 flex-col">
                <div className="flex h-12 items-center justify-between border-b border-line bg-surface px-3 md:hidden">
                    <Logo />
                    <button onClick={() => setOpen(!open)} className="rounded-md p-2 text-muted" aria-label="Menu">
                        {open ? <X size={18} /> : <Menu size={18} />}
                    </button>
                </div>
                <main className="min-h-0 flex-1"><Outlet /></main>
            </div>
        </div>
    );
}
