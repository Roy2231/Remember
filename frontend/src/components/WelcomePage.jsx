import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
    Zap, Database, Activity, ArrowRight, Eye, Cpu, Layers, Shield, Plug, Terminal
} from 'lucide-react';

function FeatureCard({ icon: Icon, title, desc }) {
    return (
        <div className="p-5 border border-zinc-800 bg-zinc-950 hover:border-zinc-600 transition-colors" data-testid={`feature-${title.toLowerCase().replace(/\s/g, '-')}`}>
            <Icon size={18} className="text-yellow-400 mb-3" />
            <h3 className="text-sm font-medium text-zinc-100 font-heading mb-1">{title}</h3>
            <p className="text-xs text-zinc-500 leading-relaxed">{desc}</p>
        </div>
    );
}

export default function WelcomePage() {
    const navigate = useNavigate();

    return (
        <div className="min-h-screen bg-black text-zinc-50" data-testid="welcome-page">
            {/* Nav */}
            <nav className="border-b border-zinc-800 px-6 py-3 flex items-center justify-between max-w-6xl mx-auto">
                <div className="flex items-center gap-2">
                    <Zap size={18} className="text-yellow-400" />
                    <span className="text-sm font-heading font-medium text-zinc-100 tracking-tight">Remember</span>
                </div>
                <div className="flex items-center gap-3">
                    <button onClick={() => navigate('/login')} className="text-xs text-zinc-500 hover:text-zinc-200 transition-colors" data-testid="nav-login-link">Sign in</button>
                    <Button size="sm" onClick={() => navigate('/signup')} className="bg-yellow-400 text-black hover:bg-yellow-500 text-xs px-4 rounded-sm" data-testid="nav-signup-button">
                        Get Started
                    </Button>
                </div>
            </nav>

            {/* Hero */}
            <section className="max-w-6xl mx-auto px-6 pt-24 pb-16 relative">
                <div className="absolute inset-0 opacity-[0.06] pointer-events-none"
                    style={{ backgroundImage: 'url(https://static.prod-images.emergentagent.com/jobs/9de7291b-0c10-419d-a09d-8974f982c028/images/9ca797c2b97d31de137560eb8260cba83f3da128fb5b0f78f1ec2f1f7a2165d6.png)', backgroundSize: 'cover', backgroundPosition: 'center' }} />
                <div className="relative">
                    <div className="flex items-center gap-2 mb-6">
                        <Badge className="text-[10px] px-2 py-0.5 border-yellow-400/30 bg-yellow-400/10 text-yellow-400 rounded-sm font-mono" variant="outline">v1.0</Badge>
                        <Badge className="text-[10px] px-2 py-0.5 border-zinc-700 bg-zinc-900 text-zinc-400 rounded-sm font-mono" variant="outline">MCP Compatible</Badge>
                    </div>
                    <h1 className="text-4xl sm:text-5xl lg:text-6xl font-heading font-medium text-zinc-100 tracking-tighter leading-[1.1] max-w-3xl">
                        Memory layer for<br /><span className="text-yellow-400">AI Agents.</span>
                    </h1>
                    <p className="text-base text-zinc-400 mt-6 max-w-xl leading-relaxed">
                        Give your agents persistent memory. Store, retrieve, and score user context across conversations.
                        See exactly how personalization works.
                    </p>
                    <div className="flex items-center gap-3 mt-8">
                        <Button onClick={() => navigate('/signup')} className="bg-yellow-400 text-black hover:bg-yellow-500 px-6 py-2.5 text-sm rounded-sm font-medium" data-testid="hero-get-started">
                            Get Started <ArrowRight size={14} className="ml-2" />
                        </Button>
                        <Button variant="outline" onClick={() => navigate('/login')} className="border-zinc-700 text-zinc-300 hover:bg-zinc-900 hover:text-zinc-100 px-6 py-2.5 text-sm rounded-sm" data-testid="hero-sign-in">
                            Sign in
                        </Button>
                    </div>
                </div>
            </section>

            {/* Pipeline */}
            <section className="max-w-5xl mx-auto px-6 pb-16">
                <div className="flex items-center gap-1 flex-wrap justify-center text-[11px] font-mono text-zinc-500 border border-zinc-800 bg-zinc-950 p-3">
                    {['INPUT', 'RETRIEVE', 'SCORE', 'FILTER', 'INJECT', 'RESPOND', 'EXTRACT'].map((step, i) => (
                        <div key={step} className="flex items-center gap-1">
                            {i > 0 && <span className="text-zinc-700">{'>'}</span>}
                            <span className={`px-2 py-1 border ${i === 2 ? 'border-yellow-400/30 text-yellow-400' : 'border-zinc-800 text-zinc-500'}`}>{step}</span>
                        </div>
                    ))}
                </div>
            </section>

            {/* Features */}
            <section className="max-w-6xl mx-auto px-6 pb-20">
                <p className="text-xs font-mono uppercase tracking-[0.2em] text-zinc-500 mb-6">Capabilities</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-zinc-800">
                    <FeatureCard icon={Eye} title="Execution Tracing" desc="Visualize every step of the memory pipeline in real time." />
                    <FeatureCard icon={Database} title="Memory Inspector" desc="Browse stored memories with relevance scores, feedback, usage." />
                    <FeatureCard icon={Activity} title="Live Evaluation" desc="Auto-tracked latency, hit rates, LoCoMo benchmarks." />
                    <FeatureCard icon={Plug} title="MCP + CLI Hook" desc="Drop-in memory for Claude Code, Emergent, or any agent." />
                    <FeatureCard icon={Layers} title="Multi-Agent" desc="Isolated memory pools per agent. Category-specific scoring." />
                    <FeatureCard icon={Shield} title="Any Database" desc="PostgreSQL, Pinecone, Weaviate, ChromaDB. Swap via config." />
                </div>
            </section>

            {/* CTA */}
            <section className="border-t border-zinc-800 py-16 bg-zinc-950">
                <div className="max-w-2xl mx-auto text-center px-6">
                    <h2 className="text-xl font-heading font-medium text-zinc-100 mb-3">Ready to give your AI a memory?</h2>
                    <p className="text-sm text-zinc-500 mb-6">Set up in under 5 minutes.</p>
                    <Button onClick={() => navigate('/signup')} className="bg-yellow-400 text-black hover:bg-yellow-500 px-8 py-2.5 text-sm rounded-sm font-medium" data-testid="cta-get-started">
                        Start Building <ArrowRight size={14} className="ml-2" />
                    </Button>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-zinc-800 py-4 px-6">
                <div className="max-w-6xl mx-auto flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <Zap size={12} className="text-zinc-700" />
                        <span className="text-[10px] font-mono text-zinc-700">remember</span>
                    </div>
                    <div className="flex items-center gap-4 text-[10px] text-zinc-700">
                        <button onClick={() => navigate('/docs')} className="hover:text-zinc-400">Docs</button>
                    </div>
                </div>
            </footer>
        </div>
    );
}
