import { Link } from 'react-router-dom';
import { CONTACT_EMAIL } from '@/lib/site';
import { ArrowRight, Boxes, Eye, Plug, ShieldCheck } from 'lucide-react';
import Logo from '@/components/Logo';
import { ThemeSwitch } from '@/components/ThemeToggle';
import { useAuth } from '@/lib/auth';
import { Card } from '@/components/ui';
import { ScoreBar, SignalLegend } from '@/components/Score';

const STAGES = ['Retrieve', 'Score', 'Filter', 'Respond', 'Extract', 'Store'];

const SAMPLE = [
    { text: 'Prefers TypeScript for new projects', relevance: 0.92, recency: 0.8, frequency: 0.5, feedback: 0.9 },
    { text: 'Deploys on Fridays are frozen', relevance: 0.55, recency: 0.6, frequency: 0.3, feedback: 0.5 },
    { text: 'Has a cat named Miso', relevance: 0.05, recency: 0.4, frequency: 0.1, feedback: 0.5 },
];

const FEATURES = [
    { icon: Eye, title: 'See every decision', body: 'Each reply comes with a trace: which memories were found, how they scored, and which were left out.' },
    { icon: Boxes, title: 'Bring your own model', body: 'OpenAI, Anthropic, Gemini, local models through Ollama, or any OpenAI-compatible server.' },
    { icon: Plug, title: 'Works with your tools', body: 'A Claude Code plugin, an MCP server for other coding tools, a CLI and a plain HTTP API.' },
    { icon: ShieldCheck, title: 'Isolated by design', body: 'One end user can never be served another user’s memories. It is tested, not assumed.' },
];

const buttonPrimary = 'inline-flex h-10 items-center gap-2 rounded-md bg-accent px-5 text-sm font-medium text-accent-fg hover:opacity-90';
const buttonSecondary = 'inline-flex h-10 items-center gap-2 rounded-md border border-line bg-surface px-5 text-sm font-medium hover:bg-sunken';

export default function Landing() {
    const { user, enabled } = useAuth();
    // On a server with sign-in, visitors who are not signed in yet are invited to make a workspace.
    const signUp = enabled && !user;
    return (
        <div className="min-h-screen">
            <header className="mx-auto flex max-w-5xl items-center justify-between px-5 py-5 sm:px-8">
                <Logo />
                <div className="flex items-center gap-3">
                    <Link to="/overview" className="text-sm font-medium text-muted hover:text-ink">{signUp ? 'Sign in' : 'Open dashboard'}</Link>
                </div>
            </header>

            <main className="mx-auto max-w-5xl px-5 pb-14 sm:px-8">
                <section className="grid items-center gap-10 py-10 lg:grid-cols-2 lg:py-16">
                    <div>
                        <p className="label text-accent-text">Open source · MIT</p>
                        <h1 className="mt-3 text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
                            Memory for AI agents that you can inspect.
                        </h1>
                        <p className="mt-4 max-w-md text-base leading-relaxed text-muted">
                            Remember stores what your agent learns about each person, decides what is worth
                            recalling, and shows its reasoning for every reply.
                        </p>
                        <div className="mt-7 flex flex-wrap gap-3">
                            <Link to="/overview" className={buttonPrimary}>{signUp ? 'Get started free' : 'Open the dashboard'} <ArrowRight size={15} /></Link>
                            <a href="https://github.com/Roy2231/remember" className={buttonSecondary}>View on GitHub</a>
                        </div>
                    </div>

                    <Card className="p-5">
                        <div className="label">How a memory is chosen</div>
                        <p className="mt-1 text-sm text-muted">Query: “What should I use for my new project?”</p>
                        <ul className="mt-4 space-y-4">
                            {SAMPLE.map((m) => (
                                <li key={m.text}>
                                    <div className="mb-1.5 text-sm">{m.text}</div>
                                    <ScoreBar memory={m} />
                                </li>
                            ))}
                        </ul>
                        <SignalLegend className="mt-5 border-t border-line pt-4" />
                    </Card>
                </section>

                <section aria-label="Pipeline" className="rounded-lg border border-line bg-surface p-5">
                    <div className="label">Every turn runs the same pipeline</div>
                    <ol className="mt-3 flex flex-wrap items-center gap-2 text-sm">
                        {STAGES.map((stage, i) => (
                            <li key={stage} className="flex items-center gap-2">
                                <span className="rounded-md bg-sunken px-2.5 py-1 font-medium">{stage}</span>
                                {i < STAGES.length - 1 && <ArrowRight size={14} className="text-faint" />}
                            </li>
                        ))}
                    </ol>
                </section>

                <section className="mt-10 grid gap-4 sm:grid-cols-2">
                    {FEATURES.map(({ icon: Icon, title, body }) => (
                        <Card key={title} className="p-5">
                            <Icon size={18} className="text-accent-text" />
                            <h2 className="mt-3 text-base font-semibold">{title}</h2>
                            <p className="mt-1 text-sm leading-relaxed text-muted">{body}</p>
                        </Card>
                    ))}
                </section>
            </main>

            <footer className="mx-auto max-w-5xl px-5 sm:px-8">
                <div className="flex items-center justify-between border-t border-line py-5">
                    <span className="text-sm text-muted"><span className="hidden md:inline">Open source under the </span>MIT license<span className="hidden md:inline">.</span></span>
                    <div className="flex items-center gap-4 text-sm text-muted">
                        <Link to="/terms" className="hover:text-ink">Terms</Link>
                        <Link to="/privacy" className="hover:text-ink">Privacy</Link>
                        <a href={`mailto:${CONTACT_EMAIL}`} className="hover:text-ink">
                            <span className="sm:hidden">Contact</span><span className="hidden sm:inline">{CONTACT_EMAIL}</span>
                        </a>
                        <ThemeSwitch />
                    </div>
                </div>
            </footer>
        </div>
    );
}
