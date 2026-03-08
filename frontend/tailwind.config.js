/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                // Institutional dark theme colors
                terminal: {
                    bg: '#0a0e17',
                    panel: '#111827',
                    border: '#1f2937',
                    hover: '#1e293b',
                    accent: '#3b82f6',
                    success: '#10b981',
                    danger: '#ef4444',
                    warning: '#f59e0b',
                    muted: '#6b7280',
                    text: '#e5e7eb',
                },
                candle: {
                    green: '#22c55e',
                    red: '#ef4444',
                    wick: '#9ca3af',
                },
            },
            fontFamily: {
                mono: ['JetBrains Mono', 'Fira Code', 'Monaco', 'monospace'],
                sans: ['Inter', 'system-ui', 'sans-serif'],
            },
            animation: {
                'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
                'slide-in': 'slideIn 0.3s ease-out',
                'fade-in': 'fadeIn 0.2s ease-out',
                'price-flash': 'priceFlash 0.5s ease-out',
            },
            keyframes: {
                slideIn: {
                    '0%': { transform: 'translateX(100%)', opacity: 0 },
                    '100%': { transform: 'translateX(0)', opacity: 1 },
                },
                fadeIn: {
                    '0%': { opacity: 0 },
                    '100%': { opacity: 1 },
                },
                priceFlash: {
                    '0%, 100%': { backgroundColor: 'transparent' },
                    '50%': { backgroundColor: 'rgba(59, 130, 246, 0.3)' },
                },
            },
        },
    },
    plugins: [],
}
