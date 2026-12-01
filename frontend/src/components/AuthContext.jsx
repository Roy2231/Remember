import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AuthContext = createContext(null);

// Add Bearer token to all requests from localStorage
axios.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
});

// When a session expires mid-use, send the user back to sign in instead of
// leaving every panel silently empty.
axios.interceptors.response.use(
    (response) => response,
    (error) => {
        const url = error?.config?.url || '';
        if (error?.response?.status === 401 && !url.includes('/api/auth/') && localStorage.getItem('access_token')) {
            localStorage.removeItem('access_token');
            window.location.assign('/login');
        }
        return Promise.reject(error);
    }
);

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    const checkAuth = useCallback(async () => {
        const token = localStorage.getItem('access_token');
        if (!token) { setUser(false); setLoading(false); return; }
        try {
            const res = await axios.get(`${API}/auth/me`);
            setUser(res.data);
        } catch {
            localStorage.removeItem('access_token');
            setUser(false);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        // CRITICAL: If returning from OAuth callback, skip the /me check.
        // AuthCallback will exchange the session_id and establish the session first.
        if (window.location.hash?.includes('session_id=')) {
            setLoading(false);
            return;
        }
        checkAuth();
    }, [checkAuth]);

    const login = async (email, password) => {
        const res = await axios.post(`${API}/auth/login`, { email, password });
        if (res.data?.token) localStorage.setItem('access_token', res.data.token);
        const userData = { id: res.data.id, email: res.data.email, name: res.data.name, role: res.data.role };
        setUser(userData);
        return userData;
    };

    const register = async (email, password, name) => {
        const res = await axios.post(`${API}/auth/register`, { email, password, name });
        if (res.data?.token) localStorage.setItem('access_token', res.data.token);
        const userData = { id: res.data.id, email: res.data.email, name: res.data.name, role: res.data.role };
        setUser(userData);
        return userData;
    };

    const logout = async () => {
        localStorage.removeItem('access_token');
        setUser(false);
    };

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout, checkAuth }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    return useContext(AuthContext);
}

export function formatApiError(err) {
    if (err == null) return 'Something went wrong.';
    // Handle axios error response
    if (err?.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (typeof detail === 'string') return detail;
        if (Array.isArray(detail)) return detail.map(e => e?.msg || JSON.stringify(e)).join(' ');
        return String(detail);
    }
    // Handle string detail passed directly
    if (typeof err === 'string') return err;
    // Handle network errors
    if (err?.message) return err.message;
    return 'Something went wrong.';
}
