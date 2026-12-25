import { useEffect, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { Github } from 'lucide-react';
import { BACKEND_URL } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import Logo from '@/components/Logo';
import { Card, ErrorNote, Spinner } from '@/components/ui';

/** What GitHub's redirect handed back in the URL fragment: a token or an error. */
function readFragment() {
    const params = new URLSearchParams(window.location.hash.slice(1));
    return { token: params.get('token'), error: params.get('error') };
}

export default function Login() {
    const { user, enabled, loading, acceptToken } = useAuth();
    const [{ token, error }] = useState(readFragment);
    const [finishing, setFinishing] = useState(Boolean(token));

    useEffect(() => {
        // Take the token (or error) out of the address bar and the browser history.
        if (token || error) window.history.replaceState(null, '', window.location.pathname);
        if (!token) return;
        acceptToken(token).finally(() => setFinishing(false));
    }, [token, error, acceptToken]);

    if (loading || finishing) return <div className="flex h-screen items-center justify-center"><Spinner /></div>;
    if (user || !enabled) return <Navigate to="/overview" replace />;

    return (
        <div className="flex min-h-screen flex-col items-center justify-center px-4 py-10">
            <Link to="/" className="mb-6"><Logo className="text-lg" /></Link>
            <Card className="w-full max-w-sm p-6">
                <h1 className="text-lg font-semibold">Sign in</h1>
                <p className="mt-1 text-sm text-muted">Sign in with your GitHub account. You get your own private workspace: your agents, keys and memories are visible only to you.</p>
                <div className="mt-5 space-y-4">
                    <ErrorNote>{error}</ErrorNote>
                    <a
                        href={`${BACKEND_URL}/api/auth/github/login`}
                        className="flex h-10 w-full items-center justify-center gap-2 rounded-md bg-ink text-sm font-medium text-bg hover:opacity-90"
                    >
                        <Github size={16} /> Continue with GitHub
                    </a>
                    <p className="text-xs text-muted">
                        Only your public profile is read. Remember gets no access to your repositories or email.
                    </p>
                    <p className="text-xs text-muted">
                        By continuing you agree to the <Link to="/terms" className="underline hover:text-ink">Terms</Link> and <Link to="/privacy" className="underline hover:text-ink">Privacy</Link> pages.
                    </p>
                </div>
            </Card>
        </div>
    );
}
