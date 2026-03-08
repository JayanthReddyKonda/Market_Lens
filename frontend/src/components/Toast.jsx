/**
 * MarketLens Toast Notification System
 * =====================================
 * Provides toast notifications for price shock alerts.
 */

import { createContext, useContext, useState, useCallback, useRef } from 'react';
import { X, TrendingUp, TrendingDown, AlertTriangle, CheckCircle, Info } from 'lucide-react';

const ToastContext = createContext(null);

/**
 * Toast types with their configurations
 */
const TOAST_TYPES = {
    priceShock: {
        icon: AlertTriangle,
        bgClass: 'bg-terminal-warning/10 border-terminal-warning',
        iconClass: 'text-terminal-warning',
    },
    priceUp: {
        icon: TrendingUp,
        bgClass: 'bg-candle-green/10 border-candle-green',
        iconClass: 'text-candle-green',
    },
    priceDown: {
        icon: TrendingDown,
        bgClass: 'bg-candle-red/10 border-candle-red',
        iconClass: 'text-candle-red',
    },
    success: {
        icon: CheckCircle,
        bgClass: 'bg-terminal-success/10 border-terminal-success',
        iconClass: 'text-terminal-success',
    },
    info: {
        icon: Info,
        bgClass: 'bg-terminal-accent/10 border-terminal-accent',
        iconClass: 'text-terminal-accent',
    },
    error: {
        icon: AlertTriangle,
        bgClass: 'bg-terminal-danger/10 border-terminal-danger',
        iconClass: 'text-terminal-danger',
    },
};

/**
 * Single Toast Component
 */
function Toast({ id, type, title, message, ticker, zScore, onClose }) {
    const config = TOAST_TYPES[type] || TOAST_TYPES.info;
    const Icon = config.icon;

    return (
        <div
            className={`
        animate-slide-in flex items-start gap-3 p-4 rounded-lg border
        shadow-lg backdrop-blur-sm max-w-sm w-full
        ${config.bgClass}
      `}
            role="alert"
        >
            <Icon className={`w-5 h-5 mt-0.5 flex-shrink-0 ${config.iconClass}`} />

            <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                    <span className="font-semibold text-terminal-text">{title}</span>
                    {ticker && (
                        <span className="font-mono text-xs px-1.5 py-0.5 bg-terminal-panel rounded">
                            {ticker}
                        </span>
                    )}
                    {zScore && (
                        <span className={`
              font-mono text-xs px-1.5 py-0.5 rounded border
              ${Math.abs(zScore) > 3 ? 'z-score-extreme' : 'z-score-high'}
            `}>
                            Z:{zScore.toFixed(1)}
                        </span>
                    )}
                </div>
                <p className="text-sm text-terminal-muted line-clamp-2">{message}</p>
            </div>

            <button
                onClick={() => onClose(id)}
                className="flex-shrink-0 p-1 hover:bg-terminal-hover rounded transition-colors"
            >
                <X className="w-4 h-4 text-terminal-muted" />
            </button>
        </div>
    );
}

/**
 * Toast Container Component
 */
function ToastContainer({ toasts, onClose }) {
    return (
        <div className="fixed top-4 right-4 z-50 flex flex-col gap-2">
            {toasts.map((toast) => (
                <Toast key={toast.id} {...toast} onClose={onClose} />
            ))}
        </div>
    );
}

/**
 * Toast Provider Component
 */
export function ToastProvider({ children }) {
    const [toasts, setToasts] = useState([]);
    // Track shown alert IDs to prevent duplicates
    const shownAlertIds = useRef(new Set());

    const addToast = useCallback((toast) => {
        const id = Date.now() + Math.random();
        const duration = toast.duration || 5000;

        setToasts((prev) => [...prev, { ...toast, id }]);

        // Auto-remove
        if (duration > 0) {
            setTimeout(() => {
                setToasts((prev) => prev.filter((t) => t.id !== id));
            }, duration);
        }

        return id;
    }, []);

    const removeToast = useCallback((id) => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
    }, []);

    /**
     * Show price shock toast for anomaly alerts (with deduplication)
     */
    const showPriceShock = useCallback((alert) => {
        // Generate unique alert ID from ticker + timestamp + direction
        const alertId = `${alert.ticker}-${alert.timestamp}-${alert.direction}`;

        // Skip if already shown
        if (shownAlertIds.current.has(alertId)) {
            return null;
        }

        // Mark as shown
        shownAlertIds.current.add(alertId);

        // Cleanup old entries (keep last 100)
        if (shownAlertIds.current.size > 100) {
            const entries = Array.from(shownAlertIds.current);
            shownAlertIds.current = new Set(entries.slice(-100));
        }

        const type = alert.direction === 'UP' ? 'priceUp' : 'priceDown';
        const direction = alert.direction === 'UP' ? '📈' : '📉';

        return addToast({
            type,
            title: `${direction} Price Shock Detected`,
            message: alert.narrative?.slice(0, 100) + '...',
            ticker: alert.ticker?.replace('.NS', ''),
            zScore: alert.z_score,
            duration: 8000,
        });
    }, [addToast]);

    const value = {
        addToast,
        removeToast,
        showPriceShock,
        // Convenience methods
        success: (title, message) => addToast({ type: 'success', title, message }),
        error: (title, message) => addToast({ type: 'error', title, message }),
        info: (title, message) => addToast({ type: 'info', title, message }),
    };

    return (
        <ToastContext.Provider value={value}>
            {children}
            <ToastContainer toasts={toasts} onClose={removeToast} />
        </ToastContext.Provider>
    );
}

/**
 * Hook to use toast notifications
 */
export function useToast() {
    const context = useContext(ToastContext);
    if (!context) {
        throw new Error('useToast must be used within a ToastProvider');
    }
    return context;
}

export default ToastProvider;
