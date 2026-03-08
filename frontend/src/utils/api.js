/**
 * MarketLens API Utilities
 * ========================
 * HTTP client for backend API communication.
 */

const API_BASE = '/api';

/**
 * Generic fetch wrapper with error handling
 */
async function fetchAPI(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;

    const response = await fetch(url, {
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
        ...options,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
}

/**
 * Fetch OHLCV data for charting
 */
export async function fetchOHLCV(ticker, days = 90) {
    return fetchAPI(`/market/ohlcv/${encodeURIComponent(ticker)}?days=${days}`);
}

/**
 * Fetch list of available tickers
 */
export async function fetchTickers() {
    return fetchAPI('/market/tickers');
}

/**
 * Fetch current price for a ticker
 */
export async function fetchCurrentPrice(ticker) {
    return fetchAPI(`/market/price/${encodeURIComponent(ticker)}`);
}

/**
 * Analyze a ticker for anomalies
 */
export async function analyzeTicker(ticker) {
    return fetchAPI('/analysis/ticker', {
        method: 'POST',
        body: JSON.stringify({ ticker }),
    });
}

/**
 * Get recent anomaly events
 */
export async function fetchRecentAnomalies(limit = 20) {
    return fetchAPI(`/analysis/recent?limit=${limit}`);
}

/**
 * Get anomaly history for a ticker
 */
export async function fetchTickerHistory(ticker, limit = 50) {
    return fetchAPI(`/analysis/history/${encodeURIComponent(ticker)}?limit=${limit}`);
}

/**
 * Get analysis statistics
 */
export async function fetchStats() {
    return fetchAPI('/analysis/stats');
}

/**
 * Get filings for a ticker
 */
export async function fetchFilings(ticker, days = 7) {
    return fetchAPI(`/filings/${encodeURIComponent(ticker)}?days=${days}`);
}

/**
 * Health check
 */
export async function fetchHealth() {
    return fetch('/health').then((r) => r.json());
}

export default {
    fetchOHLCV,
    fetchTickers,
    fetchCurrentPrice,
    analyzeTicker,
    fetchRecentAnomalies,
    fetchTickerHistory,
    fetchStats,
    fetchFilings,
    fetchHealth,
};
