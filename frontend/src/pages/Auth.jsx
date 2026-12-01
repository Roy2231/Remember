import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { api, errorMessage } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import Logo from '@/components/Logo';
import { Button, Card, ErrorNote, Field, Input } from '@/components/ui';

function AuthLayout({ title, subtitle, children, footer }) {
    return (
        <div className="flex min-h-screen flex-col items-center justify-center px-4 py-10">
            <Link to="/" className="mb-6"><Logo className="text-lg" /></Link>
            <Card className="w-full max-w-sm p-6">
                <h1 className="text-lg font-semibold">{title}</h1>
                {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
                <div className="mt-5">{children}</div>
            </Card>
            {footer && <p className="mt-5 text-sm text-muted">{footer}</p>}
        </div>
    );
}

const link = 'font-medium text-accent hover:underline';

function useSubmit(action) {
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const submit = async (e) => {
        e.preventDefault();
        setError('');
        setBusy(true);
        try { await action(); } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
    };
    return { error, busy, submit };
}

export function Login() {
    const { user, login } = useAuth();
    const navigate = useNavigate();
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const { error, busy, submit } = useSubmit(async () => { await login(email, password); navigate('/overview'); });
    if (user) return <Navigate to="/overview" replace />;

    return (
        <AuthLayout title="Sign in" footer={<>No account? <Link to="/signup" className={link}>Create one</Link></>}>
            <form onSubmit={submit} className="space-y-4">
                <ErrorNote>{error}</ErrorNote>
                <Field label="Email"><Input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
                <Field label="Password"><Input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
                <Button type="submit" variant="primary" loading={busy} className="w-full">Sign in</Button>
                <div className="text-center"><Link to="/forgot-password" className="text-sm text-muted hover:text-ink">Forgot your password?</Link></div>
            </form>
        </AuthLayout>
    );
}

export function Signup() {
    const { user, register } = useAuth();
    const navigate = useNavigate();
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const { error, busy, submit } = useSubmit(async () => { await register(email, password, name); navigate('/overview'); });
    if (user) return <Navigate to="/overview" replace />;

    return (
        <AuthLayout title="Create your account" footer={<>Already have one? <Link to="/login" className={link}>Sign in</Link></>}>
            <form onSubmit={submit} className="space-y-4">
                <ErrorNote>{error}</ErrorNote>
                <Field label="Name"><Input autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} /></Field>
                <Field label="Email"><Input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
                <Field label="Password" hint="At least 6 characters.">
                    <Input type="password" autoComplete="new-password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} />
                </Field>
                <Button type="submit" variant="primary" loading={busy} className="w-full">Create account</Button>
            </form>
        </AuthLayout>
    );
}

export function ForgotPassword() {
    const [email, setEmail] = useState('');
    const [result, setResult] = useState(null);
    const { error, busy, submit } = useSubmit(async () => setResult((await api.post('/auth/forgot-password', { email })).data));

    return (
        <AuthLayout
            title="Reset your password"
            subtitle="Enter your account email and we will create a reset link."
            footer={<Link to="/login" className={link}>Back to sign in</Link>}
        >
            {result ? (
                <div className="space-y-3 text-sm">
                    <p>If that account exists, a reset link has been created.</p>
                    {result.reset_token ? (
                        // Only returned when the server runs with DEV_RETURN_RESET_TOKEN for local development.
                        <Link to={`/reset-password?token=${result.reset_token}`} className={link}>Continue to choose a new password</Link>
                    ) : (
                        <p className="text-muted">This server does not send email yet, so ask whoever runs it for your link.</p>
                    )}
                </div>
            ) : (
                <form onSubmit={submit} className="space-y-4">
                    <ErrorNote>{error}</ErrorNote>
                    <Field label="Email"><Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
                    <Button type="submit" variant="primary" loading={busy} className="w-full">Create reset link</Button>
                </form>
            )}
        </AuthLayout>
    );
}

export function ResetPassword() {
    const [params] = useSearchParams();
    const token = params.get('token') || '';
    const [password, setPassword] = useState('');
    const [done, setDone] = useState(false);
    const { error, busy, submit } = useSubmit(async () => {
        await api.post('/auth/reset-password', { token, new_password: password });
        setDone(true);
    });

    return (
        <AuthLayout title="Choose a new password" footer={<Link to="/login" className={link}>Back to sign in</Link>}>
            {!token ? (
                <ErrorNote>This reset link is missing its token. Request a new one.</ErrorNote>
            ) : done ? (
                <p className="text-sm">Your password has been changed. <Link to="/login" className={link}>Sign in</Link></p>
            ) : (
                <form onSubmit={submit} className="space-y-4">
                    <ErrorNote>{error}</ErrorNote>
                    <Field label="New password" hint="At least 6 characters.">
                        <Input type="password" autoComplete="new-password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} />
                    </Field>
                    <Button type="submit" variant="primary" loading={busy} className="w-full">Change password</Button>
                </form>
            )}
        </AuthLayout>
    );
}
