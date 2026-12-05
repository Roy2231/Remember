import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '@/lib/api';

const AuthContext = createContext(null);

/**
 * Sign-in is optional and decided by the server. `enabled` is false when the
 * server has no GitHub app configured, and then nothing asks anyone to sign in.
 */
export function AuthProvider({ children }) {
    // undefined = still checking, null = signed out (or sign-in is off), object = signed in
    const [user, setUser] = useState(undefined);
    const [enabled, setEnabled] = useState(false);

    const load = useCallback(async () => {
        try {
            const on = (await api.get('/auth/config')).data.enabled;
            setEnabled(on);
            if (!on || !getToken()) { setUser(null); return; }
            setUser((await api.get('/auth/me')).data);
        } catch {
            setToken(null);
            setUser(null);
        }
    }, []);

    useEffect(() => { load(); }, [load]);

    /** Finish a GitHub redirect: keep the token it handed back and load the user. */
    const acceptToken = useCallback(async (token) => { setToken(token); await load(); }, [load]);

    const logout = useCallback(async () => {
        try { await api.post('/auth/logout'); } catch { /* signing out locally is enough */ }
        setToken(null);
        setUser(null);
    }, []);

    return (
        <AuthContext.Provider value={{ user, enabled, loading: user === undefined, acceptToken, logout }}>
            {children}
        </AuthContext.Provider>
    );
}

export const useAuth = () => useContext(AuthContext);
