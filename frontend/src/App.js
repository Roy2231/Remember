import { useState } from 'react';
import '@/App.css';
import { BrowserRouter, Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import ChatView from '@/components/ChatView';
import DeveloperDashboard from '@/components/DeveloperDashboard';
import { MessageSquare, LayoutDashboard } from 'lucide-react';

function NavSidebar() {
    const navigate = useNavigate();
    const location = useLocation();
    const isChat = location.pathname === '/';
    const isDashboard = location.pathname === '/dashboard';

    return (
        <div className="w-11 h-full bg-zinc-950 border-r border-zinc-800 flex flex-col items-center py-3 gap-1 shrink-0" data-testid="nav-sidebar">
            <button
                onClick={() => navigate('/')}
                className={`w-8 h-8 rounded-md flex items-center justify-center transition-colors ${isChat ? 'bg-zinc-800 text-zinc-200' : 'text-zinc-600 hover:text-zinc-400 hover:bg-zinc-900'}`}
                data-testid="nav-chat"
                title="Chat Playground"
            >
                <MessageSquare size={16} />
            </button>
            <button
                onClick={() => navigate('/dashboard')}
                className={`w-8 h-8 rounded-md flex items-center justify-center transition-colors ${isDashboard ? 'bg-zinc-800 text-zinc-200' : 'text-zinc-600 hover:text-zinc-400 hover:bg-zinc-900'}`}
                data-testid="nav-dashboard"
                title="Developer Dashboard"
            >
                <LayoutDashboard size={16} />
            </button>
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
