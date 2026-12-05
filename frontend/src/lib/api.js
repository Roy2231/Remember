import axios from 'axios';

// Empty in development (Vite proxies /api) and when the site and API share an origin.
export const BACKEND_URL = (import.meta.env.VITE_BACKEND_URL || '').replace(/\/$/, '');

// What to show people in copy-paste snippets.
export const PUBLIC_API_URL = BACKEND_URL || window.location.origin;

export const api = axios.create({ baseURL: `${BACKEND_URL}/api` });

const TOKEN_KEY = 'remember_token';
export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY); } catch { return null; } };
export const setToken = (token) => {
    try { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY); } catch { /* private mode */ }
};

api.interceptors.request.use((config) => {
    const token = getToken();
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

// When a sign-in expires mid-use, go back to the sign-in page instead of leaving every panel empty.
api.interceptors.response.use(
    (response) => response,
    (error) => {
        const url = error?.config?.url || '';
        if (error?.response?.status === 401 && !url.startsWith('/auth/') && getToken()) {
            setToken(null);
            window.location.assign('/login');
        }
        return Promise.reject(error);
    },
);

/** A readable message from an API error. */
export function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
    const detail = error?.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
    if (error?.code === 'ERR_NETWORK') return 'Cannot reach the server.';
    return fallback;
}
