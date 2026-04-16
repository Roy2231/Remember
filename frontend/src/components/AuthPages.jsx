import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth, formatApiError } from '@/components/AuthContext';
import { Button } from '@/components/ui/button';
import { Loader2, Mail, Lock, User, ArrowRight } from 'lucide-react';

export function LoginPage() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);
        try {
            await login(email, password);
            navigate('/dashboard');
        } catch (err) {
            setError(formatApiError(err.response?.data?.detail) || err.message);
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="login-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Sign in</h1>
                    <p className="text-sm text-zinc-500 mt-1">Access the memory layer dashboard</p>
                </div>
                <form onSubmit={handleSubmit} className="space-y-4">
                    {error && <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-md px-3 py-2" data-testid="login-error">{error}</div>}
                    <div className="relative">
                        <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                        <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                            data-testid="login-email" required />
                    </div>
                    <div className="relative">
                        <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                        <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                            data-testid="login-password" required />
                    </div>
                    <Button type="submit" disabled={loading} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5" data-testid="login-form-submit-button">
                        {loading ? <Loader2 size={14} className="animate-spin mr-2" /> : <ArrowRight size={14} className="mr-2" />}
                        Sign in
                    </Button>
                </form>
                <p className="text-center text-xs text-zinc-600 mt-6">
                    No account?{' '}
                    <button onClick={() => navigate('/signup')} className="text-blue-400 hover:text-blue-300 underline underline-offset-2" data-testid="link-to-signup">
                        Create one
                    </button>
                </p>
                <p className="text-center text-xs text-zinc-700 mt-3">
                    <button onClick={() => navigate('/')} className="hover:text-zinc-500 underline underline-offset-2">Back to home</button>
                </p>
            </div>
        </div>
    );
}

export function SignupPage() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [name, setName] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const { register } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        if (password.length < 6) { setError('Password must be at least 6 characters'); return; }
        setLoading(true);
        try {
            await register(email, password, name);
            navigate('/dashboard');
        } catch (err) {
            setError(formatApiError(err.response?.data?.detail) || err.message);
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="signup-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Create account</h1>
                    <p className="text-sm text-zinc-500 mt-1">Start building with persistent AI memory</p>
                </div>
                <form onSubmit={handleSubmit} className="space-y-4">
                    {error && <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-md px-3 py-2" data-testid="signup-error">{error}</div>}
                    <div className="relative">
                        <User size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                        <input type="text" value={name} onChange={e => setName(e.target.value)} placeholder="Name"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                            data-testid="signup-name" />
                    </div>
                    <div className="relative">
                        <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                        <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                            data-testid="signup-email" required />
                    </div>
                    <div className="relative">
                        <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                        <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password (min 6 chars)"
                            className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                            data-testid="signup-password" required />
                    </div>
                    <Button type="submit" disabled={loading} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5" data-testid="signup-form-submit-button">
                        {loading ? <Loader2 size={14} className="animate-spin mr-2" /> : <ArrowRight size={14} className="mr-2" />}
                        Create account
                    </Button>
                </form>
                <p className="text-center text-xs text-zinc-600 mt-6">
                    Already have an account?{' '}
                    <button onClick={() => navigate('/login')} className="text-blue-400 hover:text-blue-300 underline underline-offset-2" data-testid="link-to-login">
                        Sign in
                    </button>
                </p>
            </div>
        </div>
    );
}
