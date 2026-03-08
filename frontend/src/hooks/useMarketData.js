/**
 * MarketLens Market Data Hook
 * ===========================
 * Fetches OHLCV data from the backend API.
 */

import { useState, useEffect, useCallback } from 'react';
import { fetchOHLCV, fetchTickers, fetchCurrentPrice } from '../utils/api';

/**
 * Hook to fetch and manage market data for a ticker
 * 
 * @param {string} ticker - Stock ticker symbol
 * @param {number} days - Number of days of history
 * @returns {Object} Market data state
 */
export function useMarketData(ticker, days = 90) {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [lastUpdate, setLastUpdate] = useState(null);

    const fetchData = useCallback(async () => {
        if (!ticker) {
            setData([]);
            setLoading(false);
            return;
        }

        setLoading(true);
        setError(null);

        try {
            const response = await fetchOHLCV(ticker, days);

            if (response.data) {
                // Transform data for D3
                const transformed = response.data.map((d) => ({
                    date: new Date(d.date),
                    open: d.open,
                    high: d.high,
                    low: d.low,
                    close: d.close,
                    volume: d.volume,
                }));

                setData(transformed);
                setLastUpdate(new Date());
            }
        } catch (e) {
            console.error('Failed to fetch market data:', e);
            setError(e.message || 'Failed to load data');
        } finally {
            setLoading(false);
        }
    }, [ticker, days]);

    // Fetch on mount and when ticker changes
    useEffect(() => {
        fetchData();
    }, [fetchData]);

    return {
        data,
        loading,
        error,
        lastUpdate,
        refetch: fetchData,
    };
}

/**
 * Hook to get list of available tickers
 */
export function useTickers() {
    const [tickers, setTickers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        async function load() {
            try {
                const response = await fetchTickers();
                setTickers(response.tickers || []);
            } catch (e) {
                console.error('Failed to fetch tickers:', e);
                setError(e.message);
            } finally {
                setLoading(false);
            }
        }
        load();
    }, []);

    return { tickers, loading, error };
}

/**
 * Hook to get current price with polling
 */
export function useCurrentPrice(ticker, pollInterval = 60000) {
    const [price, setPrice] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        if (!ticker) return;

        async function fetch() {
            try {
                const response = await fetchCurrentPrice(ticker);
                setPrice(response.price);
                setError(null);
            } catch (e) {
                setError(e.message);
            } finally {
                setLoading(false);
            }
        }

        fetch();
        const interval = setInterval(fetch, pollInterval);
        return () => clearInterval(interval);
    }, [ticker, pollInterval]);

    return { price, loading, error };
}

export default useMarketData;
