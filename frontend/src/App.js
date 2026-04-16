import '@/App.css';
import { BrowserRouter, Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import ChatView from '@/components/ChatView';
import DeveloperDashboard from '@/components/DeveloperDashboard';
import IntegrationDocs from '@/components/IntegrationDocs';
import { MessageSquare, LayoutDashboard, BookOpen } from 'lucide-react';

function NavSidebar() {
    const navigate = useNavigate();
    const location = useLocation();
    const path = location.pathname;

    const navItems = [
        { path: '/', icon: MessageSquare, label: 'Chat Playground', testId: 'nav-chat' },
        { path: '/dashboard', icon: LayoutDashboard, label: 'Developer Dashboard', testId: 'nav-dashboard' },
        { path: '/docs', icon: BookOpen, label: 'Integration Docs', testId: 'nav-docs' },
    ];

    return (
        <div className="w-11 h-full bg-zinc-950 border-r border-zinc-800 flex flex-col items-center py-3 gap-1 shrink-0" data-testid="nav-sidebar">
            {navItems.map(item => (
                <button
                    key={item.path}
                    onClick={() => navigate(item.path)}
                    className={`w-8 h-8 rounded-md flex items-center justify-center transition-colors ${
                        path === item.path
                            ? 'bg-zinc-800 text-zinc-200'
                            : 'text-zinc-600 hover:text-zinc-400 hover:bg-zinc-900'
                    }`}
                    data-testid={item.testId}
                    title={item.label}
                >
                    <item.icon size={16} />
                </button>
            ))}
        </div>
    );
}

function AppLayout() {
    return (
        <div className="h-screen w-full flex overflow-hidden bg-zinc-950 text-zinc-50" data-testid="app-root">
            <NavSidebar />
            <Routes>
                <Route path="/" element={<ChatView />} />
                <Route path="/dashboard" element={<DeveloperDashboard />} />
                <Route path="/docs" element={<IntegrationDocs />} />
            </Routes>
        </div>
    );
}

function App() {
    return (
        <BrowserRouter>
            <AppLayout />
        </BrowserRouter>
    );
}

export default App;
