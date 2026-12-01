import path from 'node:path';
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, process.cwd(), '');
    // In development, /api is proxied to the backend so no CORS setup is needed.
    const backend = env.VITE_DEV_BACKEND || 'http://localhost:8001';
    return {
        plugins: [react()],
        resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
        server: { port: 3000, proxy: { '/api': { target: backend, changeOrigin: true } } },
        build: { outDir: 'build' },
    };
});
