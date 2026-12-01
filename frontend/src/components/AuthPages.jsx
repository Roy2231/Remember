import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth, formatApiError } from '@/components/AuthContext';
import { Button } from '@/components/ui/button';
import { Loader2, Mail, Lock, User, ArrowRight, ArrowLeft } from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function GoogleButton() {
    const handleGoogle = () => {
        // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
        const redirectUrl = window.location.origin + '/dashboard';
        window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
    };
    return (
        <Button variant="outline" onClick={handleGoogle} className="w-full border-zinc-700 text-zinc-300 hover:bg-zinc-900 hover:text-zinc-100 py-2.5" data-testid="google-login-button">
            <svg className="w-4 h-4 mr-2" viewBox="0 0 24 24"><path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" fill="#4285F4"/><path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/><path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/><path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/></svg>
            Continue with Google
        </Button>
    );
}

function Divider() {
    return (
        <div className="flex items-center gap-3 my-4">
            <div className="flex-1 h-px bg-zinc-800" />
            <span className="text-[10px] text-zinc-600 uppercase tracking-wider">or</span>
            <div className="flex-1 h-px bg-zinc-800" />
        </div>
    );
}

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
            setError(formatApiError(err));
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="login-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Sign in</h1>
                    <p className="text-sm text-zinc-500 mt-1">Access the memory layer dashboard</p>
                </div>

                <GoogleButton />
                <Divider />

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
                    <Button type="submit" disabled={loading} className="w-full bg-yellow-400 text-black hover:bg-yellow-500 py-2.5 rounded-sm" data-testid="login-form-submit-button">
                        {loading ? <Loader2 size={14} className="animate-spin mr-2" /> : <ArrowRight size={14} className="mr-2" />}
                        Sign in
                    </Button>
                </form>
                <div className="flex items-center justify-between mt-5">
                    <button onClick={() => navigate('/signup')} className="text-xs text-blue-400 hover:text-blue-300 underline underline-offset-2" data-testid="link-to-signup">Create account</button>
                    <button onClick={() => navigate('/forgot-password')} className="text-xs text-zinc-500 hover:text-zinc-400 underline underline-offset-2" data-testid="link-to-forgot">Forgot password?</button>
                </div>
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
            setError(formatApiError(err));
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="signup-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Create account</h1>
                    <p className="text-sm text-zinc-500 mt-1">Start building with persistent AI memory</p>
                </div>

                <GoogleButton />
                <Divider />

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
                    <button onClick={() => navigate('/login')} className="text-blue-400 hover:text-blue-300 underline underline-offset-2" data-testid="link-to-login">Sign in</button>
                </p>
            </div>
        </div>
    );
}

export function ForgotPasswordPage() {
    const [email, setEmail] = useState('');
    const [sent, setSent] = useState(false);
    const [resetToken, setResetToken] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);
        try {
            const res = await axios.post(`${BACKEND_URL}/api/auth/forgot-password`, { email });
            setSent(true);
            if (res.data?.reset_token) setResetToken(res.data.reset_token);
        } catch (err) {
            setError(formatApiError(err));
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="forgot-password-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Reset password</h1>
                    <p className="text-sm text-zinc-500 mt-1">Enter your email to receive a reset link</p>
                </div>

                {!sent ? (
                    <form onSubmit={handleSubmit} className="space-y-4">
                        {error && <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-md px-3 py-2">{error}</div>}
                        <div className="relative">
                            <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                            <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email"
                                className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                                data-testid="forgot-email" required />
                        </div>
                        <Button type="submit" disabled={loading} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5" data-testid="forgot-submit">
                            {loading ? <Loader2 size={14} className="animate-spin mr-2" /> : null}
                            Send Reset Link
                        </Button>
                    </form>
                ) : (
                    <div className="space-y-4" data-testid="reset-token-display">
                        <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-md p-3 text-xs text-emerald-400">
                            If an account exists with that email, a reset link has been sent.
                        </div>
                        {/* The API only returns the token when the server runs with DEV_RETURN_RESET_TOKEN. */}
                        {resetToken && (
                            <>
                                <div className="bg-zinc-900 border border-zinc-800 rounded-md p-3">
                                    <p className="text-[10px] text-zinc-500 mb-1">Reset Token (dev mode):</p>
                                    <code className="text-xs font-mono text-zinc-300 break-all select-all">{resetToken}</code>
                                </div>
                                <Button onClick={() => navigate(`/reset-password?token=${encodeURIComponent(resetToken)}`)} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5" data-testid="go-to-reset">
                                    Reset Password
                                </Button>
                            </>
                        )}
                    </div>
                )}

                <p className="text-center text-xs text-zinc-700 mt-5">
                    <button onClick={() => navigate('/login')} className="hover:text-zinc-500 underline underline-offset-2">
                        <ArrowLeft size={11} className="inline mr-1" />Back to login
                    </button>
                </p>
            </div>
        </div>
    );
}

export function ResetPasswordPage() {
    const [password, setPassword] = useState('');
    const [confirm, setConfirm] = useState('');
    const [success, setSuccess] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const navigate = useNavigate();

    const params = new URLSearchParams(window.location.search);
    const token = params.get('token') || '';

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        if (password !== confirm) { setError('Passwords do not match'); return; }
        if (password.length < 6) { setError('Password must be at least 6 characters'); return; }
        setLoading(true);
        try {
            await axios.post(`${BACKEND_URL}/api/auth/reset-password`, { token, new_password: password });
            setSuccess(true);
        } catch (err) {
            setError(formatApiError(err));
        } finally { setLoading(false); }
    };

    return (
        <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4" data-testid="reset-password-page">
            <div className="w-full max-w-sm">
                <div className="text-center mb-8">
                    <h1 className="text-2xl font-heading font-semibold text-zinc-100 tracking-tight">Set new password</h1>
                </div>

                {!success ? (
                    <form onSubmit={handleSubmit} className="space-y-4">
                        {error && <div className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-md px-3 py-2">{error}</div>}
                        <div className="relative">
                            <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                            <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="New password"
                                className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                                data-testid="reset-password-input" required />
                        </div>
                        <div className="relative">
                            <Lock size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-600" />
                            <input type="password" value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="Confirm password"
                                className="w-full bg-zinc-900 border border-zinc-800 rounded-md pl-9 pr-3 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:outline-none focus:ring-1 focus:ring-zinc-600"
                                data-testid="reset-confirm-input" required />
                        </div>
                        <Button type="submit" disabled={loading} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5" data-testid="reset-submit">
                            {loading ? <Loader2 size={14} className="animate-spin mr-2" /> : null}
                            Reset Password
                        </Button>
                    </form>
                ) : (
                    <div className="space-y-4">
                        <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-md p-3 text-xs text-emerald-400" data-testid="reset-success">
                            Password reset successfully!
                        </div>
                        <Button onClick={() => navigate('/login')} className="w-full bg-zinc-100 text-zinc-900 hover:bg-zinc-300 py-2.5">
                            <ArrowRight size={14} className="mr-2" />Sign in
                        </Button>
                    </div>
                )}
            </div>
        </div>
    );
}

export function AuthCallback() {
    const { checkAuth } = useAuth();
    const navigate = useNavigate();
    const [processed, setProcessed] = useState(false);

    useState(() => {
        if (processed) return;
        const hash = window.location.hash;
        const match = hash.match(/session_id=([^&]+)/);
        if (!match) { return; }
        const sessionId = match[1];
        setProcessed(true);
        (async () => {
            try {
                const res = await axios.get(`${BACKEND_URL}/api/auth/google/callback?session_id=${sessionId}`);
                if (res.data?.token) localStorage.setItem('access_token', res.data.token);
                await checkAuth();
                navigate('/dashboard', { replace: true });
            } catch {
                navigate('/login');
            }
        })();
    });

    if (!processed && !window.location.hash?.includes('session_id=')) {
        navigate('/login');
    }

    return <div className="h-screen bg-zinc-950 flex items-center justify-center"><Loader2 size={20} className="animate-spin text-zinc-600" /></div>;
}
