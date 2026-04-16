import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
    Brain, Zap, Database, Activity, GitBranch, Shield, ArrowRight,
    BarChart3, Plug, Terminal, Eye, Cpu, Layers
} from 'lucide-react';

function FeatureCard({ icon: Icon, title, desc, color }) {
    return (
        <div className="p-5 bg-zinc-900/50 border border-zinc-800 rounded-md hover:border-zinc-700 transition-colors">
            <div className={`w-9 h-9 rounded-md flex items-center justify-center mb-3 ${color}`}>
                <Icon size={18} />
            </div>
            <h3 className="text-sm font-semibold text-zinc-200 font-heading mb-1">{title}</h3>
            <p className="text-xs text-zinc-500 leading-relaxed">{desc}</p>
        </div>
    );
}

export default function WelcomePage() {
    const navigate = useNavigate();

    return (
        <div className="min-h-screen bg-zinc-950 text-zinc-50" data-testid="welcome-page">
            {/* Nav */}
            <nav className="border-b border-zinc-800/50 px-6 py-3 flex items-center justify-between max-w-6xl mx-auto">
                <div className="flex items-center gap-2">
                    <Brain size={20} className="text-blue-400" />
                    <span className="text-sm font-heading font-semibold text-zinc-200">MemoryLayer</span>
                </div>
                <div className="flex items-center gap-3">
                    <button onClick={() => navigate('/login')} className="text-xs text-zinc-400 hover:text-zinc-200 transition-colors" data-testid="nav-login-link">
                        Sign in
                    </button>
                    <Button size="sm" onClick={() => navigate('/signup')} className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 text-xs px-4" data-testid="nav-signup-button">
                        Get Started
                    </Button>
                </div>
            </nav>

            {/* Hero */}
            <section className="max-w-6xl mx-auto px-6 pt-20 pb-16 text-center">
                <div className="flex items-center justify-center gap-2 mb-4">
                    <Badge className="text-[10px] px-2 py-0.5 border-emerald-500/30 bg-emerald-500/10 text-emerald-400" variant="outline">Open Source</Badge>
                    <Badge className="text-[10px] px-2 py-0.5 border-blue-500/30 bg-blue-500/10 text-blue-400" variant="outline">MCP Compatible</Badge>
                </div>
                <h1 className="text-4xl sm:text-5xl lg:text-6xl font-heading font-semibold text-zinc-100 tracking-tight leading-tight max-w-3xl mx-auto">
                    Persistent memory for <span className="text-blue-400">every AI agent</span>
                </h1>
                <p className="text-base sm:text-lg text-zinc-400 mt-5 max-w-2xl mx-auto leading-relaxed">
                    Give your AI agents long-term memory. Store, retrieve, and score user context across conversations.
                    Visualize exactly how personalization works — no more black boxes.
                </p>
                <div className="flex items-center justify-center gap-3 mt-8">
                    <Button onClick={() => navigate('/signup')} className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 px-6 py-2.5 text-sm" data-testid="hero-get-started">
                        <ArrowRight size={14} className="mr-2" />Get Started Free
                    </Button>
                    <Button variant="outline" onClick={() => navigate('/login')} className="border-zinc-700 text-zinc-300 hover:bg-zinc-900 hover:text-zinc-100 px-6 py-2.5 text-sm" data-testid="hero-sign-in">
                        Sign in
                    </Button>
                </div>
                <p className="text-[10px] text-zinc-700 mt-4">No credit card required</p>
            </section>

            {/* Pipeline visual */}
            <section className="max-w-4xl mx-auto px-6 pb-16">
                <div className="flex items-center gap-2 flex-wrap justify-center text-xs text-zinc-400 bg-zinc-900/30 border border-zinc-800 rounded-md p-4">
                    {['User Message', 'Recall Memories', 'Score Relevance', 'Filter Threshold', 'Inject Context', 'AI Responds', 'Extract & Store'].map((step, i) => (
                        <div key={step} className="flex items-center gap-2">
                            {i > 0 && <ArrowRight size={12} className="text-zinc-700" />}
                            <span className="px-2.5 py-1.5 bg-zinc-800/80 rounded-md text-zinc-400">{step}</span>
                        </div>
                    ))}
                </div>
            </section>

            {/* Features */}
            <section className="max-w-6xl mx-auto px-6 pb-20">
                <div className="text-center mb-10">
                    <h2 className="text-xl sm:text-2xl font-heading font-semibold text-zinc-100">Everything you need to build with memory</h2>
                    <p className="text-sm text-zinc-500 mt-2">From prototype to production, transparent AI memory for any agent</p>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    <FeatureCard icon={Eye} title="Execution Tracing" desc="Visualize every step of the memory pipeline in real time — retrieval, scoring, filtering, response." color="bg-blue-500/10 text-blue-400" />
                    <FeatureCard icon={Database} title="Memory Inspector" desc="Browse all stored memories with relevance scores, feedback, usage counts. Search, filter, toggle." color="bg-emerald-500/10 text-emerald-400" />
                    <FeatureCard icon={Activity} title="Live Evaluation" desc="Auto-tracked latency, hit rates, and on-demand LoCoMo benchmarks. QA accuracy, retrieval quality." color="bg-violet-500/10 text-violet-400" />
                    <FeatureCard icon={Plug} title="MCP + CLI Hook" desc="Drop-in memory layer for Claude Code, Emergent, or any agent. Single Python file, zero dependencies." color="bg-amber-500/10 text-amber-400" />
                    <FeatureCard icon={Layers} title="Multi-Agent Support" desc="Create separate agents with isolated memory pools. Each agent gets its own API key and user tracking." color="bg-cyan-500/10 text-cyan-400" />
                    <FeatureCard icon={Shield} title="Connect Any Database" desc="PostgreSQL, MongoDB, Pinecone, Weaviate, ChromaDB. Swap backends with a config change." color="bg-rose-500/10 text-rose-400" />
                </div>
            </section>

            {/* CTA */}
            <section className="border-t border-zinc-800 bg-zinc-900/30 py-16">
                <div className="max-w-2xl mx-auto text-center px-6">
                    <h2 className="text-xl font-heading font-semibold text-zinc-100 mb-3">Ready to give your AI a memory?</h2>
                    <p className="text-sm text-zinc-500 mb-6">Set up in under 5 minutes. No infrastructure to manage.</p>
                    <Button onClick={() => navigate('/signup')} className="bg-zinc-100 text-zinc-900 hover:bg-zinc-300 px-8 py-2.5 text-sm" data-testid="cta-get-started">
                        <ArrowRight size={14} className="mr-2" />Start Building
                    </Button>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-zinc-800 py-6 px-6">
                <div className="max-w-6xl mx-auto flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <Brain size={14} className="text-zinc-700" />
                        <span className="text-[10px] font-mono text-zinc-700">MemoryLayer</span>
                    </div>
                    <div className="flex items-center gap-4 text-[10px] text-zinc-700">
                        <button onClick={() => navigate('/docs')} className="hover:text-zinc-400">Docs</button>
                        <button onClick={() => navigate('/login')} className="hover:text-zinc-400">Sign in</button>
                    </div>
                </div>
            </footer>
        </div>
    );
}
