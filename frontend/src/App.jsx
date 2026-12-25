import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from '@/lib/auth';
import AppShell from '@/components/AppShell';
import { Spinner } from '@/components/ui';
import Login from '@/pages/Login';
import Landing from '@/pages/Landing';
import Overview from '@/pages/Overview';
import Playground from '@/pages/Playground';
import Agents from '@/pages/Agents';
import Users from '@/pages/Users';
import ApiKeys from '@/pages/ApiKeys';
import ModelKey from '@/pages/ModelKey';
import Evaluation from '@/pages/Evaluation';
import Tuning from '@/pages/Tuning';
import ImportData from '@/pages/ImportData';
import Integrations from '@/pages/Integrations';
import { Privacy, Terms } from '@/pages/Legal';

/** The dashboard. Asks for a sign-in only when the server has it switched on. */
function Protected() {
    const { user, enabled, loading } = useAuth();
    if (loading) return <div className="flex h-screen items-center justify-center"><Spinner /></div>;
    if (enabled && !user) return <Navigate to="/login" replace />;
    return <AppShell />;
}

export default function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <Routes>
                    <Route path="/" element={<Landing />} />
                    <Route path="/login" element={<Login />} />
                    <Route path="/terms" element={<Terms />} />
                    <Route path="/privacy" element={<Privacy />} />
                    <Route element={<Protected />}>
                        <Route path="/overview" element={<Overview />} />
                        <Route path="/playground" element={<Playground />} />
                        <Route path="/agents" element={<Agents />} />
                        <Route path="/users" element={<Users />} />
                        <Route path="/keys" element={<ApiKeys />} />
                        <Route path="/model" element={<ModelKey />} />
                        <Route path="/evaluation" element={<Evaluation />} />
                        <Route path="/tuning" element={<Tuning />} />
                        <Route path="/import" element={<ImportData />} />
                        <Route path="/integrations" element={<Integrations />} />
                    </Route>
                    {/* Old paths */}
                    <Route path="/dashboard" element={<Navigate to="/overview" replace />} />
                    <Route path="/docs" element={<Navigate to="/integrations" replace />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </AuthProvider>
        </BrowserRouter>
    );
}
