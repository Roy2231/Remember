import '@/App.css';
import { BrowserRouter, Routes, Route, useNavigate, useLocation, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from '@/components/AuthContext';
import WelcomePage from '@/components/WelcomePage';
import { LoginPage, SignupPage, ForgotPasswordPage, ResetPasswordPage, AuthCallback } from '@/components/AuthPages';
import ChatView from '@/components/ChatView';
import DeveloperDashboard from '@/components/DeveloperDashboard';
import IntegrationDocs from '@/components/IntegrationDocs';
import { FlaskConical, LayoutDashboard, BookOpen, LogOut, Loader2, Zap } from 'lucide-react';

function ProtectedRoute({ children }) {
    const { user, loading } = useAuth();
    if (loading) return <div className="h-screen w-full bg-black flex items-center justify-center"><Loader2 size={20} className="animate-spin text-zinc-600" /></div>;
    if (!user) return <Navigate to="/login" replace />;
    return children;
}

function NavSidebar() {
    const navigate = useNavigate();
    const location = useLocation();
    const { logout } = useAuth();
    const path = location.pathname;

    const navItems = [
        { path: '/dashboard', icon: LayoutDashboard, label: 'Dashboard', testId: 'nav-dashboard' },
        { path: '/playground', icon: FlaskConical, label: 'Playground', testId: 'nav-playground' },
        { path: '/docs', icon: BookOpen, label: 'Docs', testId: 'nav-docs' },
    ];

    return (
        <div className="w-11 h-full bg-black border-r border-zinc-800 flex flex-col items-center py-3 gap-1 shrink-0" data-testid="nav-sidebar">
            <div className="w-8 h-8 flex items-center justify-center mb-2">
                <Zap size={16} className="text-yellow-400" />
            </div>
            {navItems.map(item => (
                <button
                    key={item.path}
                    onClick={() => navigate(item.path)}
                    className={`w-8 h-8 flex items-center justify-center transition-colors ${
                        path === item.path
                            ? 'bg-zinc-900 text-yellow-400 border-l-2 border-yellow-400'
                            : 'text-zinc-600 hover:text-zinc-400 hover:bg-zinc-950'
                    }`}
                    data-testid={item.testId}
                    title={item.label}
                >
                    <item.icon size={15} />
                </button>
            ))}
            <div className="flex-1" />
            <button
                onClick={async () => { await logout(); navigate('/'); }}
                className="w-8 h-8 flex items-center justify-center text-zinc-700 hover:text-red-400 hover:bg-zinc-950 transition-colors"
                data-testid="nav-logout"
                title="Sign out"
            >
                <LogOut size={14} />
            </button>
        </div>
    );
}

function ProtectedApp({ page }) {
    const content = {
        dashboard: <DeveloperDashboard />,
        playground: <ChatView />,
        docs: <IntegrationDocs />,
    };
    return (
        <ProtectedRoute>
            <div className="h-screen w-full flex overflow-hidden bg-black text-zinc-50" data-testid="app-root">
                <NavSidebar />
                {content[page] || <DeveloperDashboard />}
            </div>
        </ProtectedRoute>
    );
}

function AppRouter() {
    const location = useLocation();
    if (location.hash?.includes('session_id=')) return <AuthCallback />;
    return (
        <Routes>
            <Route path="/" element={<WelcomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/dashboard" element={<ProtectedApp page="dashboard" />} />
            <Route path="/playground" element={<ProtectedApp page="playground" />} />
            <Route path="/docs" element={<ProtectedApp page="docs" />} />
            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}

function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <AppRouter />
            </AuthProvider>
        </BrowserRouter>
    );
}

export default App;
