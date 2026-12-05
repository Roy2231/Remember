import axios from 'axios';

// Empty in development (Vite proxies /api) and when the site and API share an origin.
export const BACKEND_URL = (import.meta.env.VITE_BACKEND_URL || '').replace(/\/$/, '');

// What to show people in copy-paste snippets.
export const PUBLIC_API_URL = BACKEND_URL || window.location.origin;

export const api = axios.create({ baseURL: `${BACKEND_URL}/api` });

/** A readable message from an API error. */
export function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
    const detail = error?.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
    if (error?.code === 'ERR_NETWORK') return 'Cannot reach the server.';
    return fallback;
}
