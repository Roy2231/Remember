import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '@/lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    // undefined = still checking, null = signed out, object = signed in
    const [user, setUser] = useState(undefined);

    useEffect(() => {
        if (!getToken()) { setUser(null); return; }
        api.get('/auth/me').then((res) => setUser(res.data)).catch(() => { setToken(null); setUser(null); });
    }, []);

    const finish = useCallback((data) => {
        setToken(data.token);
        setUser({ id: data.id, email: data.email, name: data.name, role: data.role });
    }, []);

    const login = useCallback(async (email, password) => finish((await api.post('/auth/login', { email, password })).data), [finish]);
    const register = useCallback(async (email, password, name) => finish((await api.post('/auth/register', { email, password, name })).data), [finish]);
    const logout = useCallback(async () => {
        try { await api.post('/auth/logout'); } catch { /* signing out locally is enough */ }
        setToken(null);
        setUser(null);
    }, []);

    return <AuthContext.Provider value={{ user, loading: user === undefined, login, register, logout }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
