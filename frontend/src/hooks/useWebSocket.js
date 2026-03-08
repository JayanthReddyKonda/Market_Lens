/**
 * MarketLens WebSocket Hook
 * =========================
 * Real-time connection to /ws/alerts for live anomaly streaming.
 */

import { useState, useEffect, useCallback, useRef } from 'react';

const WS_URL = 'ws://localhost:8000/ws/alerts';
const RECONNECT_DELAY = 3000;
const MAX_RECONNECT_ATTEMPTS = 10;
const HEARTBEAT_INTERVAL = 25000;

/**
 * Connection states for WebSocket
 */
export const ConnectionState = {
    CONNECTING: 'connecting',
    CONNECTED: 'connected',
    DISCONNECTED: 'disconnected',
    ERROR: 'error',
};

/**
 * Custom hook for WebSocket connection to MarketLens alerts
 * 
 * @param {Object} options - Configuration options
 * @param {Function} options.onAlert - Callback when alert received
 * @param {Function} options.onHeartbeat - Callback for heartbeat
 * @param {boolean} options.autoConnect - Auto-connect on mount (default: true)
 * @returns {Object} WebSocket state and controls
 */
export function useWebSocket({
    onAlert,
    onHeartbeat,
    autoConnect = true,
} = {}) {
    const [connectionState, setConnectionState] = useState(ConnectionState.DISCONNECTED);
    const [lastMessage, setLastMessage] = useState(null);
    const [alerts, setAlerts] = useState([]);
    const [error, setError] = useState(null);

    const wsRef = useRef(null);
    const reconnectAttempts = useRef(0);
    const reconnectTimeoutRef = useRef(null);
    const heartbeatIntervalRef = useRef(null);

    /**
     * Send ping to keep connection alive
     */
    const sendPing = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send('ping');
        }
    }, []);

    // Store callbacks in refs to avoid dependency changes triggering reconnects
    const onAlertRef = useRef(onAlert);
    const onHeartbeatRef = useRef(onHeartbeat);

    useEffect(() => {
        onAlertRef.current = onAlert;
        onHeartbeatRef.current = onHeartbeat;
    }, [onAlert, onHeartbeat]);

    /**
     * Handle incoming WebSocket messages
     */
    const handleMessage = useCallback((event) => {
        try {
            const data = JSON.parse(event.data);
            setLastMessage(data);

            switch (data.type) {
                case 'alert':
                    // New anomaly alert - deduplicate by event_id
                    setAlerts((prev) => {
                        // Check if we already have this event
                        const eventId = data.event_id || `${data.ticker}_${data.timestamp}`;
                        const exists = prev.some(a =>
                            (a.event_id && a.event_id === eventId) ||
                            (a.ticker === data.ticker && a.timestamp === data.timestamp)
                        );
                        if (exists) {
                            return prev;
                        }
                        return [{ ...data, event_id: eventId }, ...prev].slice(0, 100);
                    });
                    onAlertRef.current?.(data);
                    break;

                case 'heartbeat':
                    onHeartbeatRef.current?.(data);
                    break;

                case 'connection':
                    // Connection confirmed
                    break;

                case 'pong':
                    // Heartbeat response
                    break;

                default:
                    // Unknown message type - ignore
                    break;
            }
        } catch (e) {
            console.error('Failed to parse WebSocket message:', e);
        }
    }, []); // No dependencies - uses refs for callbacks

    /**
     * Connect to WebSocket server
     */
    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            return;
        }

        setConnectionState(ConnectionState.CONNECTING);
        setError(null);

        try {
            wsRef.current = new WebSocket(WS_URL);

            wsRef.current.onopen = () => {
                setConnectionState(ConnectionState.CONNECTED);
                reconnectAttempts.current = 0;

                // Start heartbeat
                heartbeatIntervalRef.current = setInterval(sendPing, HEARTBEAT_INTERVAL);
            };

            wsRef.current.onmessage = handleMessage;

            wsRef.current.onclose = (event) => {
                setConnectionState(ConnectionState.DISCONNECTED);

                // Clear heartbeat
                if (heartbeatIntervalRef.current) {
                    clearInterval(heartbeatIntervalRef.current);
                }

                // Attempt reconnection
                if (reconnectAttempts.current < MAX_RECONNECT_ATTEMPTS) {
                    reconnectAttempts.current++;

                    reconnectTimeoutRef.current = setTimeout(() => {
                        connect();
                    }, RECONNECT_DELAY);
                }
            };

            wsRef.current.onerror = (event) => {
                console.error('WebSocket error:', event);
                setConnectionState(ConnectionState.ERROR);
                setError('Connection failed');
            };
        } catch (e) {
            console.error('Failed to create WebSocket:', e);
            setConnectionState(ConnectionState.ERROR);
            setError(e.message);
        }
    }, [handleMessage, sendPing]);

    /**
     * Disconnect from WebSocket server
     */
    const disconnect = useCallback(() => {
        if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
        }
        if (heartbeatIntervalRef.current) {
            clearInterval(heartbeatIntervalRef.current);
        }
        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }
        setConnectionState(ConnectionState.DISCONNECTED);
    }, []);

    /**
     * Clear all stored alerts
     */
    const clearAlerts = useCallback(() => {
        setAlerts([]);
    }, []);

    /**
     * Dismiss a single alert by event_id, timestamp, or ticker
     */
    const dismissAlert = useCallback((timestampOrEventId, ticker) => {
        setAlerts((prev) => prev.filter((a) => {
            // If it's an event_id match
            if (a.event_id === timestampOrEventId) return false;
            // Fallback to timestamp + ticker match
            if (a.timestamp === timestampOrEventId && a.ticker === ticker) return false;
            return true;
        }));
    }, []);

    // Auto-connect on mount (only once)
    useEffect(() => {
        if (autoConnect) {
            connect();
        }

        return () => {
            disconnect();
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [autoConnect]); // Only re-run if autoConnect changes

    return {
        connectionState,
        isConnected: connectionState === ConnectionState.CONNECTED,
        lastMessage,
        alerts,
        error,
        connect,
        disconnect,
        clearAlerts,
        dismissAlert,
    };
}

export default useWebSocket;
