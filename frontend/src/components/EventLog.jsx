/**
 * MarketLens Event Log Sidebar
 * ============================
 * Real-time list of detected anomalies with Z-scores and summaries.
 */

import { useState } from 'react';
import {
    AlertTriangle,
    TrendingUp,
    TrendingDown,
    Clock,
    ChevronRight,
    X,
    Activity,
} from 'lucide-react';

/**
 * Format timestamp to relative time
 */
function formatRelativeTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = Math.floor((now - date) / 1000);

    if (diff < 60) return 'Just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return date.toLocaleDateString();
}

/**
 * Get Z-score severity class
 */
function getZScoreClass(zScore) {
    const abs = Math.abs(zScore);
    if (abs > 3.5) return 'z-score-extreme';
    if (abs > 3.0) return 'z-score-high';
    return 'z-score-moderate';
}

/**
 * Single Event Card Component
 */
function EventCard({ event, isSelected, onClick, onDismiss }) {
    const isUp = event.direction === 'UP';
    const TrendIcon = isUp ? TrendingUp : TrendingDown;

    const handleDismiss = (e) => {
        e.stopPropagation();
        onDismiss?.(event.timestamp, event.ticker);
    };

    return (
        <div
            className={`
        p-3 rounded-lg border cursor-pointer transition-all duration-200 relative group
        ${isSelected
                    ? 'bg-terminal-accent/10 border-terminal-accent'
                    : 'bg-terminal-panel border-terminal-border hover:border-terminal-muted'
                }
      `}
            onClick={() => onClick(event)}
        >
            {/* Dismiss button */}
            <button
                onClick={handleDismiss}
                className="absolute top-2 right-2 p-1 rounded opacity-0 group-hover:opacity-100
                           hover:bg-terminal-hover transition-all duration-200"
                title="Dismiss"
            >
                <X className="w-3 h-3 text-terminal-muted hover:text-terminal-text" />
            </button>
            {/* Header */}
            <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                    <TrendIcon
                        className={`w-4 h-4 ${isUp ? 'text-candle-green' : 'text-candle-red'}`}
                    />
                    <span className="font-mono font-semibold text-terminal-text">
                        {event.ticker?.replace('.NS', '')}
                    </span>
                </div>

                <span className={`
          px-2 py-0.5 rounded text-xs font-mono border
          ${getZScoreClass(event.z_score)}
        `}>
                    Z: {event.z_score?.toFixed(2)}
                </span>
            </div>

            {/* Price Info */}
            <div className="flex items-center gap-3 mb-2 text-sm">
                <span className={`font-mono ${isUp ? 'text-candle-green' : 'text-candle-red'}`}>
                    {isUp ? '+' : ''}{event.delta_percent?.toFixed(2)}%
                </span>
                <span className="text-terminal-muted">
                    ₹{event.price?.toFixed(2)}
                </span>
            </div>

            {/* Narrative Preview */}
            <p className="text-xs text-terminal-muted line-clamp-2 leading-relaxed">
                {event.narrative}
            </p>

            {/* Timestamp */}
            <div className="flex items-center gap-1 mt-2 text-xs text-terminal-muted">
                <Clock className="w-3 h-3" />
                {formatRelativeTime(event.timestamp)}
            </div>
        </div>
    );
}

/**
 * Event Detail Panel
 */
function EventDetail({ event, onClose }) {
    if (!event) return null;

    const isUp = event.direction === 'UP';
    const TrendIcon = isUp ? TrendingUp : TrendingDown;

    return (
        <div className="bg-terminal-bg border-t border-terminal-border p-4">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    <TrendIcon
                        className={`w-5 h-5 ${isUp ? 'text-candle-green' : 'text-candle-red'}`}
                    />
                    <span className="font-mono font-bold text-lg text-terminal-text">
                        {event.ticker?.replace('.NS', '')}
                    </span>
                </div>
                <button
                    onClick={onClose}
                    className="p-1 hover:bg-terminal-hover rounded transition-colors"
                >
                    <X className="w-4 h-4 text-terminal-muted" />
                </button>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-2 gap-3 mb-4">
                <div className="bg-terminal-panel p-3 rounded-lg">
                    <div className="text-xs text-terminal-muted mb-1">Z-Score</div>
                    <div className={`font-mono font-bold text-lg ${Math.abs(event.z_score) > 3 ? 'text-terminal-danger' : 'text-terminal-warning'
                        }`}>
                        {event.z_score?.toFixed(4)}
                    </div>
                </div>

                <div className="bg-terminal-panel p-3 rounded-lg">
                    <div className="text-xs text-terminal-muted mb-1">Price Change</div>
                    <div className={`font-mono font-bold text-lg ${isUp ? 'text-candle-green' : 'text-candle-red'
                        }`}>
                        {isUp ? '+' : ''}{event.delta_percent?.toFixed(2)}%
                    </div>
                </div>

                <div className="bg-terminal-panel p-3 rounded-lg">
                    <div className="text-xs text-terminal-muted mb-1">Current Price</div>
                    <div className="font-mono font-bold text-lg text-terminal-text">
                        ₹{event.price?.toFixed(2)}
                    </div>
                </div>

                <div className="bg-terminal-panel p-3 rounded-lg">
                    <div className="text-xs text-terminal-muted mb-1">Direction</div>
                    <div className={`font-mono font-bold text-lg ${isUp ? 'text-candle-green' : 'text-candle-red'
                        }`}>
                        {event.direction}
                    </div>
                </div>
            </div>

            {/* Narrative */}
            <div className="mb-4">
                <div className="text-xs text-terminal-muted mb-2 flex items-center gap-1">
                    <Activity className="w-3 h-3" />
                    Gemini Causal Analysis
                </div>
                <p className="text-sm text-terminal-text leading-relaxed bg-terminal-panel p-3 rounded-lg">
                    {event.narrative}
                </p>
            </div>

            {/* Entities */}
            {event.spacy_entities && Object.keys(event.spacy_entities).length > 0 && (
                <div>
                    <div className="text-xs text-terminal-muted mb-2">Extracted Entities</div>
                    <div className="flex flex-wrap gap-2">
                        {Object.entries(event.spacy_entities).map(([type, values]) => (
                            values?.map((value, i) => (
                                <span
                                    key={`${type}-${i}`}
                                    className="px-2 py-1 bg-terminal-accent/20 text-terminal-accent 
                           text-xs rounded font-mono"
                                >
                                    {type}: {value}
                                </span>
                            ))
                        ))}
                    </div>
                </div>
            )}

            {/* Timestamp */}
            <div className="mt-4 pt-3 border-t border-terminal-border text-xs text-terminal-muted">
                Detected: {new Date(event.timestamp).toLocaleString()}
            </div>
        </div>
    );
}

/**
 * Event Log Sidebar Component
 */
export default function EventLog({
    events = [],
    selectedEvent,
    onEventSelect,
    onClear,
    onDismiss,
    isConnected
}) {
    return (
        <div className="h-full flex flex-col bg-terminal-bg border-l border-terminal-border">
            {/* Header */}
            <div className="p-4 border-b border-terminal-border">
                <div className="flex items-center justify-between mb-2">
                    <h2 className="font-semibold text-terminal-text flex items-center gap-2">
                        <AlertTriangle className="w-4 h-4 text-terminal-warning" />
                        Anomaly Feed
                    </h2>

                    {/* Connection indicator */}
                    <div className="flex items-center gap-2">
                        <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-candle-green animate-pulse' : 'bg-terminal-danger'
                            }`} />
                        <span className="text-xs text-terminal-muted">
                            {isConnected ? 'Live' : 'Offline'}
                        </span>
                    </div>
                </div>

                <div className="flex items-center justify-between">
                    <span className="text-xs text-terminal-muted">
                        {events.length} events
                    </span>
                    {events.length > 0 && (
                        <button
                            onClick={onClear}
                            className="text-xs text-terminal-muted hover:text-terminal-text 
                       transition-colors"
                        >
                            Clear all
                        </button>
                    )}
                </div>
            </div>

            {/* Event List */}
            <div className="flex-1 overflow-y-auto p-3 space-y-2">
                {events.length === 0 ? (
                    <div className="text-center py-8">
                        <Activity className="w-8 h-8 text-terminal-muted mx-auto mb-2" />
                        <p className="text-sm text-terminal-muted">
                            No anomalies detected yet
                        </p>
                        <p className="text-xs text-terminal-muted mt-1">
                            Monitoring NSE Top 50...
                        </p>
                    </div>
                ) : (
                    events.map((event, index) => (
                        <EventCard
                            key={`${event.ticker}-${event.timestamp}-${index}`}
                            event={event}
                            isSelected={selectedEvent?.timestamp === event.timestamp &&
                                selectedEvent?.ticker === event.ticker}
                            onClick={onEventSelect}
                            onDismiss={onDismiss}
                        />
                    ))
                )}
            </div>

            {/* Selected Event Detail */}
            {selectedEvent && (
                <EventDetail
                    event={selectedEvent}
                    onClose={() => onEventSelect(null)}
                />
            )}
        </div>
    );
}
