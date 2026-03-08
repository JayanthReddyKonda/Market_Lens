/**
 * MarketLens Ticker Selector
 * ==========================
 * Dropdown selector for NSE Top 50 stocks with favorites.
 */

import { useState, useRef, useEffect } from 'react';
import { ChevronDown, Search, X, Star, TrendingUp } from 'lucide-react';

/**
 * Default popular tickers for quick access
 */
const DEFAULT_POPULAR = [
    'RELIANCE.NS',
    'TCS.NS',
    'HDFCBANK.NS',
    'INFY.NS',
    'SBIN.NS',
    'ICICIBANK.NS',
];

const FAVORITES_KEY = 'marketlens_favorites';

/**
 * Load favorites from localStorage
 */
function loadFavorites() {
    try {
        const saved = localStorage.getItem(FAVORITES_KEY);
        return saved ? JSON.parse(saved) : DEFAULT_POPULAR;
    } catch {
        return DEFAULT_POPULAR;
    }
}

/**
 * Save favorites to localStorage
 */
function saveFavorites(favorites) {
    try {
        localStorage.setItem(FAVORITES_KEY, JSON.stringify(favorites));
    } catch (e) {
        console.error('Failed to save favorites:', e);
    }
}

/**
 * Format ticker for display
 */
function formatTicker(ticker) {
    return ticker?.replace('.NS', '').replace('.BO', '');
}

/**
 * Normalize ticker input (add .NS suffix if needed)
 */
function normalizeTicker(input) {
    const cleaned = input.trim().toUpperCase();
    if (!cleaned) return null;
    if (cleaned.endsWith('.NS') || cleaned.endsWith('.BO')) return cleaned;
    return `${cleaned}.NS`;  // Default to NSE
}

/**
 * Ticker Selector Component
 */
export default function TickerSelector({
    tickers = [],
    selectedTicker,
    onSelect,
    loading = false,
}) {
    const [isOpen, setIsOpen] = useState(false);
    const [search, setSearch] = useState('');
    const [favorites, setFavorites] = useState(loadFavorites);
    const [customTickers, setCustomTickers] = useState([]);  // User-added tickers
    const containerRef = useRef(null);

    // Combined list: NSE Top 50 + custom tickers
    const allTickers = [...new Set([...tickers, ...customTickers])];

    // Filter tickers based on search
    const filteredTickers = allTickers.filter((ticker) =>
        ticker.toLowerCase().includes(search.toLowerCase())
    );

    // Check if search is a new custom ticker (not in list)
    const isCustomSearch = search.trim().length >= 2 &&
        !allTickers.some(t => t.toLowerCase().includes(search.toLowerCase()));

    // Close dropdown on outside click
    useEffect(() => {
        function handleClickOutside(event) {
            if (containerRef.current && !containerRef.current.contains(event.target)) {
                setIsOpen(false);
            }
        }

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleSelect = (ticker) => {
        onSelect(ticker);
        setIsOpen(false);
        setSearch('');
    };

    const handleAddCustomTicker = () => {
        const normalized = normalizeTicker(search);
        if (normalized && !allTickers.includes(normalized)) {
            setCustomTickers(prev => [...prev, normalized]);
        }
        if (normalized) {
            onSelect(normalized);
        }
        setIsOpen(false);
        setSearch('');
    };

    const toggleFavorite = (ticker, e) => {
        e.stopPropagation();
        setFavorites(prev => {
            const newFavorites = prev.includes(ticker)
                ? prev.filter(t => t !== ticker)
                : [...prev, ticker];
            saveFavorites(newFavorites);
            return newFavorites;
        });
    };

    const isFavorite = (ticker) => favorites.includes(ticker);

    return (
        <div ref={containerRef} className="relative">
            {/* Trigger Button */}
            <button
                onClick={() => setIsOpen(!isOpen)}
                className={`
          flex items-center gap-2 px-4 py-2 rounded-lg border
          bg-terminal-panel border-terminal-border
          hover:border-terminal-muted transition-colors
          ${isOpen ? 'border-terminal-accent' : ''}
        `}
                disabled={loading}
            >
                <TrendingUp className="w-4 h-4 text-terminal-accent" />
                <span className="font-mono font-medium text-terminal-text">
                    {selectedTicker ? formatTicker(selectedTicker) : 'Select Ticker'}
                </span>
                <ChevronDown
                    className={`w-4 h-4 text-terminal-muted transition-transform ${isOpen ? 'rotate-180' : ''
                        }`}
                />
            </button>

            {/* Dropdown */}
            {isOpen && (
                <div
                    className="absolute top-full left-0 mt-2 w-72 bg-terminal-bg border 
                     border-terminal-border rounded-lg shadow-xl z-50 animate-fade-in"
                >
                    {/* Search Input */}
                    <div className="p-2 border-b border-terminal-border">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-terminal-muted" />
                            <input
                                type="text"
                                placeholder="Search or type ticker..."
                                value={search}
                                onChange={(e) => setSearch(e.target.value)}
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter') {
                                        if (filteredTickers.length === 1) {
                                            handleSelect(filteredTickers[0]);
                                        } else if (isCustomSearch) {
                                            handleAddCustomTicker();
                                        }
                                    }
                                }}
                                className="w-full pl-9 pr-8 py-2 bg-terminal-panel border border-terminal-border
                         rounded-lg text-sm text-terminal-text placeholder-terminal-muted
                         focus:outline-none focus:border-terminal-accent"
                                autoFocus
                            />
                            {search && (
                                <button
                                    onClick={() => setSearch('')}
                                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 
                           hover:bg-terminal-hover rounded"
                                >
                                    <X className="w-3 h-3 text-terminal-muted" />
                                </button>
                            )}
                        </div>
                    </div>

                    {/* Favorites Section */}
                    {!search && favorites.filter(t => allTickers.includes(t)).length > 0 && (
                        <div className="p-2 border-b border-terminal-border">
                            <div className="text-xs text-terminal-muted mb-2 px-2 flex items-center gap-1">
                                <Star className="w-3 h-3 fill-terminal-warning text-terminal-warning" />
                                Favorites (click ★ to add/remove)
                            </div>
                            <div className="flex flex-wrap gap-1">
                                {favorites.filter((t) => allTickers.includes(t)).map((ticker) => (
                                    <button
                                        key={ticker}
                                        onClick={() => handleSelect(ticker)}
                                        className={`
                      px-2 py-1 text-xs font-mono rounded transition-colors
                      ${selectedTicker === ticker
                                                ? 'bg-terminal-accent text-white'
                                                : 'bg-terminal-panel text-terminal-text hover:bg-terminal-hover'
                                            }
                    `}
                                    >
                                        {formatTicker(ticker)}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Add Custom Ticker Option */}
                    {isCustomSearch && (
                        <div className="p-2 border-b border-terminal-border">
                            <button
                                onClick={handleAddCustomTicker}
                                className="w-full px-3 py-2 text-left rounded-lg transition-colors
                                    bg-terminal-accent/20 hover:bg-terminal-accent/30 text-terminal-accent
                                    flex items-center gap-2"
                            >
                                <TrendingUp className="w-4 h-4" />
                                <span className="font-mono text-sm">
                                    Add "{normalizeTicker(search)}"
                                </span>
                                <span className="text-xs text-terminal-muted ml-auto">
                                    Press Enter
                                </span>
                            </button>
                        </div>
                    )}

                    {/* Ticker List */}
                    <div className="max-h-64 overflow-y-auto p-2">
                        {filteredTickers.length === 0 && !isCustomSearch ? (
                            <div className="text-center py-4 text-sm text-terminal-muted">
                                No tickers found
                            </div>
                        ) : (
                            <div className="space-y-0.5">
                                {filteredTickers.map((ticker) => (
                                    <button
                                        key={ticker}
                                        onClick={() => handleSelect(ticker)}
                                        className={`
                      w-full px-3 py-2 text-left rounded-lg transition-colors
                      flex items-center justify-between group
                      ${selectedTicker === ticker
                                                ? 'bg-terminal-accent/20 text-terminal-accent'
                                                : 'hover:bg-terminal-hover text-terminal-text'
                                            }
                    `}
                                    >
                                        <span className="font-mono text-sm">
                                            {formatTicker(ticker)}
                                        </span>
                                        <Star
                                            className={`w-4 h-4 cursor-pointer transition-colors
                                                ${isFavorite(ticker)
                                                    ? 'fill-terminal-warning text-terminal-warning'
                                                    : 'text-terminal-muted hover:text-terminal-warning opacity-50 hover:opacity-100'
                                                }`}
                                            onClick={(e) => toggleFavorite(ticker, e)}
                                        />
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Footer */}
                    <div className="p-2 border-t border-terminal-border text-xs text-terminal-muted text-center">
                        {tickers.length} NSE Stocks{customTickers.length > 0 ? ` + ${customTickers.length} Custom` : ''} • {favorites.length} Favorited
                    </div>
                </div>
            )}
        </div>
    );
}
