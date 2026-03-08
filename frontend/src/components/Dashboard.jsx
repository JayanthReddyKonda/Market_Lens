/**
 * MarketLens Dashboard
 * ====================
 * Main dashboard component - Institutional dark-themed trading terminal.
 * 
 * Layout:
 * ┌─────────────────────────────────────────────────────────┐
 * │ Header (Logo, Connection Status, Ticker Selector)       │
 * ├─────────────────────────────────────────┬───────────────┤
 * │                                         │               │
 * │           Candlestick Chart             │  Event Log    │
 * │           (D3.js + Events)              │  Sidebar      │
 * │                                         │               │
 * ├─────────────────────────────────────────┴───────────────┤
 * │ Footer Stats Bar                                        │
 * └─────────────────────────────────────────────────────────┘
 */

import { useState, useEffect, useCallback } from 'react';
import {
    Activity,
    Wifi,
    WifiOff,
    RefreshCw,
    Clock,
    TrendingUp,
    TrendingDown,
    BarChart3,
    Zap,
    Database,
} from 'lucide-react';

import CandleChart from './CandleChart';
import EventLog from './EventLog';
import TickerSelector from './TickerSelector';
import { useWebSocket, ConnectionState } from '../hooks/useWebSocket';
import { useMarketData, useTickers, useCurrentPrice } from '../hooks/useMarketData';
import { useToast } from './Toast';
import { fetchStats, fetchRecentAnomalies } from '../utils/api';

/**
 * Header Component
 */
function Header({
    selectedTicker,
    onTickerSelect,
    tickers,
    tickersLoading,
    isConnected,
    currentPrice,
    priceLoading,
}) {
    return (
        <header className="bg-terminal-panel border-b border-terminal-border px-4 py-3">
            <div className="flex items-center justify-between">
                {/* Logo & Title */}
                <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-terminal-accent to-blue-600 
                          flex items-center justify-center">
                            <Zap className="w-5 h-5 text-white" />
                        </div>
                        <div>
                            <h1 className="font-bold text-terminal-text leading-none">
                                MarketLens
                            </h1>
                            <p className="text-xs text-terminal-muted">
                                Real-Time Causal Engine
                            </p>
                        </div>
                    </div>

                    <div className="h-8 w-px bg-terminal-border" />

                    {/* Ticker Selector */}
                    <TickerSelector
                        tickers={tickers}
                        selectedTicker={selectedTicker}
                        onSelect={onTickerSelect}
                        loading={tickersLoading}
                    />

                    {/* Current Price */}
                    {selectedTicker && !priceLoading && currentPrice && (
                        <div className="flex items-center gap-2 px-3 py-1.5 bg-terminal-bg rounded-lg">
                            <span className="text-xs text-terminal-muted">LTP</span>
                            <span className="font-mono font-bold text-terminal-text">
                                ₹{currentPrice.toFixed(2)}
                            </span>
                        </div>
                    )}
                </div>

                {/* Status Indicators */}
                <div className="flex items-center gap-4">
                    {/* WebSocket Status */}
                    <div className="flex items-center gap-2 px-3 py-1.5 bg-terminal-bg rounded-lg">
                        {isConnected ? (
                            <>
                                <Wifi className="w-4 h-4 text-candle-green" />
                                <span className="text-xs text-candle-green font-medium">Connected</span>
                                <span className="w-2 h-2 bg-candle-green rounded-full animate-pulse" />
                            </>
                        ) : (
                            <>
                                <WifiOff className="w-4 h-4 text-terminal-danger" />
                                <span className="text-xs text-terminal-danger font-medium">Disconnected</span>
                            </>
                        )}
                    </div>

                    {/* Time */}
                    <div className="flex items-center gap-2 text-terminal-muted">
                        <Clock className="w-4 h-4" />
                        <span className="text-xs font-mono">
                            {new Date().toLocaleTimeString()}
                        </span>
                    </div>
                </div>
            </div>
        </header>
    );
}

/**
 * Stats Footer Component
 */
function StatsFooter({ stats, loading }) {
    return (
        <footer className="bg-terminal-panel border-t border-terminal-border px-4 py-2">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-6">
                    {/* Total Events */}
                    <div className="flex items-center gap-2">
                        <Database className="w-4 h-4 text-terminal-muted" />
                        <span className="text-xs text-terminal-muted">Total Events:</span>
                        <span className="text-xs font-mono text-terminal-text">
                            {loading ? '...' : stats?.total_events || 0}
                        </span>
                    </div>

                    {/* Active Alerts */}
                    <div className="flex items-center gap-2">
                        <Activity className="w-4 h-4 text-terminal-warning" />
                        <span className="text-xs text-terminal-muted">Active:</span>
                        <span className="text-xs font-mono text-terminal-warning">
                            {loading ? '...' : stats?.active_alerts || 0}
                        </span>
                    </div>

                    {/* Up Movements */}
                    <div className="flex items-center gap-2">
                        <TrendingUp className="w-4 h-4 text-candle-green" />
                        <span className="text-xs text-terminal-muted">Up:</span>
                        <span className="text-xs font-mono text-candle-green">
                            {loading ? '...' : stats?.up_movements || 0}
                        </span>
                    </div>

                    {/* Down Movements */}
                    <div className="flex items-center gap-2">
                        <TrendingDown className="w-4 h-4 text-candle-red" />
                        <span className="text-xs text-terminal-muted">Down:</span>
                        <span className="text-xs font-mono text-candle-red">
                            {loading ? '...' : stats?.down_movements || 0}
                        </span>
                    </div>

                    {/* Avg Z-Score */}
                    <div className="flex items-center gap-2">
                        <BarChart3 className="w-4 h-4 text-terminal-accent" />
                        <span className="text-xs text-terminal-muted">Avg Z:</span>
                        <span className="text-xs font-mono text-terminal-accent">
                            {loading ? '...' : stats?.avg_z_score?.toFixed(2) || '0.00'}
                        </span>
                    </div>
                </div>

                <div className="text-xs text-terminal-muted">
                    Monitoring NSE Top 50 • 60s Poll Interval
                </div>
            </div>
        </footer>
    );
}

/**
 * Loading Skeleton for Chart
 */
function ChartSkeleton() {
    return (
        <div className="w-full h-full bg-terminal-panel rounded-lg p-4 flex items-center justify-center">
            <div className="text-center">
                <RefreshCw className="w-8 h-8 text-terminal-muted animate-spin mx-auto mb-2" />
                <p className="text-sm text-terminal-muted">Loading chart data...</p>
            </div>
        </div>
    );
}

/**
 * Main Dashboard Component
 */
export default function Dashboard() {
    // State
    const [selectedTicker, setSelectedTicker] = useState('RELIANCE.NS');
    const [selectedEvent, setSelectedEvent] = useState(null);
    const [stats, setStats] = useState(null);
    const [statsLoading, setStatsLoading] = useState(true);
    const [chartEvents, setChartEvents] = useState([]);
    const [historicalAlerts, setHistoricalAlerts] = useState([]);  // Alerts from DB

    // Hooks
    const { tickers, loading: tickersLoading } = useTickers();
    const { data: marketData, loading: dataLoading, refetch } = useMarketData(selectedTicker, 90);
    const { price: currentPrice, loading: priceLoading } = useCurrentPrice(selectedTicker);
    const toast = useToast();

    // WebSocket connection
    const {
        isConnected,
        alerts,
        clearAlerts,
        dismissAlert,
    } = useWebSocket({
        onAlert: (alert) => {
            // Show toast notification
            toast.showPriceShock(alert);

            // Add to chart events if same ticker
            if (alert.ticker === selectedTicker) {
                setChartEvents((prev) => [alert, ...prev].slice(0, 20));
            }
        },
        onHeartbeat: () => {
            // Heartbeat received - connection alive
        },
    });

    // Load stats
    useEffect(() => {
        async function loadStats() {
            try {
                const data = await fetchStats();
                setStats(data);
            } catch (e) {
                console.error('Failed to load stats:', e);
            } finally {
                setStatsLoading(false);
            }
        }
        loadStats();
        const interval = setInterval(loadStats, 30000); // Refresh every 30s
        return () => clearInterval(interval);
    }, []);

    // Load historical alerts from DB on mount (survives page refresh)
    useEffect(() => {
        async function loadHistoricalAlerts() {
            try {
                const data = await fetchRecentAnomalies(100);  // Load last 100 alerts
                // Normalize the data to match WebSocket format
                const normalized = data.map(event => ({
                    ...event,
                    // Standardize keys
                    price: event.price ?? event.current_price,
                    summary: event.summary ?? event.narrative,
                    narrative: event.narrative ?? event.summary,
                }));
                setHistoricalAlerts(normalized);
            } catch (e) {
                console.error('Failed to load historical alerts:', e);
            }
        }
        loadHistoricalAlerts();
    }, []);

    // Load historical events for selected ticker
    useEffect(() => {
        async function loadEvents() {
            try {
                const data = await fetchRecentAnomalies(50);
                const tickerEvents = data.filter((e) => e.ticker === selectedTicker);
                setChartEvents(tickerEvents);
            } catch (e) {
                console.error('Failed to load events:', e);
            }
        }
        if (selectedTicker) {
            loadEvents();
        }
    }, [selectedTicker]);

    // Handle ticker change
    const handleTickerSelect = useCallback((ticker) => {
        setSelectedTicker(ticker);
        setSelectedEvent(null);
    }, []);

    // Handle event selection (from sidebar)
    const handleEventSelect = useCallback((event) => {
        setSelectedEvent(event);
        // If event is for different ticker, switch to it
        if (event && event.ticker !== selectedTicker) {
            setSelectedTicker(event.ticker);
        }
    }, [selectedTicker]);

    // Helper to get unique ID for an event
    const getEventId = (event) => {
        if (event.event_id) return event.event_id;
        // Fallback: generate from ticker + normalized timestamp
        const ts = String(event.timestamp || '').slice(0, 19).replace(/[-:T]/g, '');
        return `${event.ticker}_${ts}`;
    };

    // Combine real-time alerts with historical events for chart
    const allEvents = [...alerts.filter((a) => a.ticker === selectedTicker), ...chartEvents];
    const uniqueEvents = allEvents.filter(
        (event, index, self) =>
            index === self.findIndex((e) => getEventId(e) === getEventId(event))
    );

    // Combine WebSocket alerts with historical alerts for EventLog (deduplicated by event_id)
    const combinedAlerts = [...alerts, ...historicalAlerts.filter(
        h => !alerts.some(a => getEventId(a) === getEventId(h))
    )].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp)).slice(0, 100);

    // Clear handler that also clears historical
    const handleClearAll = useCallback(() => {
        clearAlerts();
        setHistoricalAlerts([]);
    }, [clearAlerts]);

    // Dismiss handler that also removes from historical (uses event_id)
    const handleDismiss = useCallback((timestampOrEventId, ticker) => {
        dismissAlert(timestampOrEventId, ticker);
        setHistoricalAlerts(prev => prev.filter(a => {
            const eventId = getEventId(a);
            // Match by event_id or timestamp+ticker
            if (eventId === timestampOrEventId) return false;
            if (a.timestamp === timestampOrEventId && a.ticker === ticker) return false;
            return true;
        }));
    }, [dismissAlert]);

    return (
        <div className="h-screen flex flex-col bg-terminal-bg">
            {/* Header */}
            <Header
                selectedTicker={selectedTicker}
                onTickerSelect={handleTickerSelect}
                tickers={tickers}
                tickersLoading={tickersLoading}
                isConnected={isConnected}
                currentPrice={currentPrice}
                priceLoading={priceLoading}
            />

            {/* Main Content */}
            <div className="flex-1 flex overflow-hidden">
                {/* Chart Area */}
                <div className="flex-1 p-4">
                    <div className="h-full bg-terminal-panel rounded-lg border border-terminal-border overflow-hidden">
                        {/* Chart Header */}
                        <div className="px-4 py-3 border-b border-terminal-border flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <h2 className="font-mono font-semibold text-terminal-text">
                                    {selectedTicker?.replace('.NS', '')}
                                </h2>
                                <span className="text-xs px-2 py-0.5 bg-terminal-bg rounded text-terminal-muted">
                                    NSE
                                </span>
                                <span className="text-xs text-terminal-muted">
                                    90 Day Chart
                                </span>
                            </div>

                            <div className="flex items-center gap-2">
                                {uniqueEvents.length > 0 && (
                                    <span className="text-xs px-2 py-1 bg-terminal-warning/20 text-terminal-warning 
                                 rounded-full border border-terminal-warning/30">
                                        {uniqueEvents.length} Events
                                    </span>
                                )}
                                <button
                                    onClick={refetch}
                                    className="p-2 hover:bg-terminal-hover rounded-lg transition-colors"
                                    title="Refresh data"
                                >
                                    <RefreshCw className={`w-4 h-4 text-terminal-muted ${dataLoading ? 'animate-spin' : ''
                                        }`} />
                                </button>
                            </div>
                        </div>

                        {/* Chart */}
                        <div className="h-[calc(100%-52px)]">
                            {dataLoading ? (
                                <ChartSkeleton />
                            ) : (
                                <CandleChart
                                    data={marketData}
                                    events={uniqueEvents}
                                    onEventClick={handleEventSelect}
                                />
                            )}
                        </div>
                    </div>
                </div>

                {/* Event Log Sidebar */}
                <div className="w-80 flex-shrink-0">
                    <EventLog
                        events={combinedAlerts}
                        selectedEvent={selectedEvent}
                        onEventSelect={handleEventSelect}
                        onClear={handleClearAll}
                        onDismiss={handleDismiss}
                        isConnected={isConnected}
                    />
                </div>
            </div>

            {/* Stats Footer */}
            <StatsFooter stats={stats} loading={statsLoading} />
        </div>
    );
}
