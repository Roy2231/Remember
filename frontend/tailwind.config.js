const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
    content: ['./index.html', './src/**/*.{js,jsx}'],
    theme: {
        extend: {
            colors: {
                bg: v('bg'), surface: v('surface'), sunken: v('sunken'), line: v('line'),
                ink: v('ink'), muted: v('muted'), faint: v('faint'),
                accent: { DEFAULT: v('accent'), fg: v('accent-fg'), soft: v('accent-soft'), text: v('accent-text') },
                ok: v('ok'), warn: v('warn'), bad: v('bad'),
                sig: { relevance: v('sig-relevance'), recency: v('sig-recency'), frequency: v('sig-frequency'), feedback: v('sig-feedback') },
            },
            fontFamily: {
                sans: ['ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'sans-serif'],
                mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'Liberation Mono', 'monospace'],
            },
            boxShadow: { card: '0 1px 2px rgb(0 0 0 / 0.04), 0 1px 1px rgb(0 0 0 / 0.03)' },
        },
    },
    plugins: [],
};
