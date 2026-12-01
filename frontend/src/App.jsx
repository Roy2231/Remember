import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from '@/lib/auth';
import AppShell from '@/components/AppShell';
import { Spinner } from '@/components/ui';
import Landing from '@/pages/Landing';
import { ForgotPassword, Login, ResetPassword, Signup } from '@/pages/Auth';
import Overview from '@/pages/Overview';
import Playground from '@/pages/Playground';
import Agents from '@/pages/Agents';
import Users from '@/pages/Users';
import ApiKeys from '@/pages/ApiKeys';
import Evaluation from '@/pages/Evaluation';
import Tuning from '@/pages/Tuning';
import ImportData from '@/pages/ImportData';
import Integrations from '@/pages/Integrations';

function Protected() {
    const { user, loading } = useAuth();
    if (loading) return <div className="flex h-screen items-center justify-center"><Spinner /></div>;
    if (!user) return <Navigate to="/login" replace />;
    return <AppShell />;
}

export default function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <Routes>
                    <Route path="/" element={<Landing />} />
                    <Route path="/login" element={<Login />} />
                    <Route path="/signup" element={<Signup />} />
                    <Route path="/forgot-password" element={<ForgotPassword />} />
                    <Route path="/reset-password" element={<ResetPassword />} />
                    <Route element={<Protected />}>
                        <Route path="/overview" element={<Overview />} />
                        <Route path="/playground" element={<Playground />} />
                        <Route path="/agents" element={<Agents />} />
                        <Route path="/users" element={<Users />} />
                        <Route path="/keys" element={<ApiKeys />} />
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
