/**
 * MarketLens D3.js Candlestick Chart
 * ===================================
 * High-performance candlestick chart with event layer overlay.
 * 
 * Features:
 * - OHLCV candlestick rendering
 * - Event markers for anomalies
 * - Interactive tooltips with narratives
 * - Responsive resizing
 * - Zoom and pan support
 */

import { useRef, useEffect, useCallback, useState, memo } from 'react';
import * as d3 from 'd3';

/**
 * D3 Candlestick Chart Component
 * 
 * @param {Object} props
 * @param {Array} props.data - OHLCV data array
 * @param {Array} props.events - Anomaly events to mark
 * @param {number} props.width - Chart width
 * @param {number} props.height - Chart height
 * @param {Function} props.onEventClick - Callback when event marker clicked
 */
function CandleChart({
    data = [],
    events = [],
    width = 800,
    height = 500,
    onEventClick,
}) {
    const svgRef = useRef(null);
    const containerRef = useRef(null);
    const tooltipRef = useRef(null);
    const [dimensions, setDimensions] = useState({ width, height });
    const [hoveredEvent, setHoveredEvent] = useState(null);
    const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

    // Chart margins
    const margin = { top: 20, right: 60, bottom: 30, left: 60 };
    const innerWidth = dimensions.width - margin.left - margin.right;
    const innerHeight = dimensions.height - margin.top - margin.bottom;

    // Resize observer
    useEffect(() => {
        const container = containerRef.current;
        if (!container) return;

        const observer = new ResizeObserver((entries) => {
            for (const entry of entries) {
                const { width: w, height: h } = entry.contentRect;
                setDimensions({ width: w, height: Math.max(h, 400) });
            }
        });

        observer.observe(container);
        return () => observer.disconnect();
    }, []);

    // Render chart
    useEffect(() => {
        if (!data.length || !svgRef.current) return;

        const svg = d3.select(svgRef.current);
        svg.selectAll('*').remove();

        // Create main group
        const g = svg
            .append('g')
            .attr('transform', `translate(${margin.left},${margin.top})`);

        // Scales
        const xScale = d3
            .scaleBand()
            .domain(data.map((d) => d.date))
            .range([0, innerWidth])
            .padding(0.3);

        const yExtent = [
            d3.min(data, (d) => d.low) * 0.995,
            d3.max(data, (d) => d.high) * 1.005,
        ];

        const yScale = d3
            .scaleLinear()
            .domain(yExtent)
            .range([innerHeight, 0])
            .nice();

        // Grid lines
        const gridLines = g.append('g').attr('class', 'grid');

        gridLines
            .selectAll('.grid-line-h')
            .data(yScale.ticks(8))
            .join('line')
            .attr('class', 'grid-line')
            .attr('x1', 0)
            .attr('x2', innerWidth)
            .attr('y1', (d) => yScale(d))
            .attr('y2', (d) => yScale(d))
            .attr('stroke', '#1f2937')
            .attr('stroke-dasharray', '2,4');

        // Y Axis
        const yAxis = d3.axisRight(yScale).ticks(8).tickFormat(d3.format(',.0f'));

        g.append('g')
            .attr('class', 'axis y-axis')
            .attr('transform', `translate(${innerWidth}, 0)`)
            .call(yAxis);

        // X Axis (show every nth label)
        const tickInterval = Math.ceil(data.length / 10);
        const xAxis = d3
            .axisBottom(xScale)
            .tickValues(data.filter((_, i) => i % tickInterval === 0).map((d) => d.date))
            .tickFormat(d3.timeFormat('%b %d'));

        g.append('g')
            .attr('class', 'axis x-axis')
            .attr('transform', `translate(0, ${innerHeight})`)
            .call(xAxis);

        // Candlesticks group
        const candlesGroup = g.append('g').attr('class', 'candles');

        // Draw wicks
        candlesGroup
            .selectAll('.wick')
            .data(data)
            .join('line')
            .attr('class', 'candle-wick')
            .attr('x1', (d) => xScale(d.date) + xScale.bandwidth() / 2)
            .attr('x2', (d) => xScale(d.date) + xScale.bandwidth() / 2)
            .attr('y1', (d) => yScale(d.high))
            .attr('y2', (d) => yScale(d.low))
            .attr('stroke', '#9ca3af')
            .attr('stroke-width', 1);

        // Draw candle bodies
        candlesGroup
            .selectAll('.candle')
            .data(data)
            .join('rect')
            .attr('class', 'candle-body')
            .attr('x', (d) => xScale(d.date))
            .attr('y', (d) => yScale(Math.max(d.open, d.close)))
            .attr('width', xScale.bandwidth())
            .attr('height', (d) => Math.max(1, Math.abs(yScale(d.open) - yScale(d.close))))
            .attr('fill', (d) => (d.close >= d.open ? '#22c55e' : '#ef4444'))
            .attr('stroke', (d) => (d.close >= d.open ? '#16a34a' : '#dc2626'))
            .attr('stroke-width', 1)
            .attr('rx', 1);

        // Event markers layer
        const eventsGroup = g.append('g').attr('class', 'events');

        // Match events to candle dates
        const eventMap = new Map();
        events.forEach((event) => {
            const eventDate = new Date(event.timestamp);
            // Find closest candle
            const closest = data.reduce((prev, curr) => {
                const prevDiff = Math.abs(prev.date - eventDate);
                const currDiff = Math.abs(curr.date - eventDate);
                return currDiff < prevDiff ? curr : prev;
            }, data[0]);
            if (closest) {
                eventMap.set(closest.date.toISOString(), event);
            }
        });

        // Draw event markers
        eventMap.forEach((event, dateStr) => {
            const date = new Date(dateStr);
            const candle = data.find((d) => d.date.toISOString() === dateStr);
            if (!candle) return;

            const x = xScale(candle.date) + xScale.bandwidth() / 2;
            const y = yScale(candle.high) - 15;

            // Vertical line
            eventsGroup
                .append('line')
                .attr('class', 'event-line')
                .attr('x1', x)
                .attr('x2', x)
                .attr('y1', 0)
                .attr('y2', innerHeight)
                .attr('stroke', event.direction === 'UP' ? '#22c55e' : '#ef4444')
                .attr('stroke-width', 1)
                .attr('stroke-dasharray', '4,4')
                .attr('opacity', 0.5);

            // Event marker (diamond shape)
            const markerSize = 10;
            eventsGroup
                .append('path')
                .attr('class', 'event-marker anomaly-marker')
                .attr('d', d3.symbol().type(d3.symbolDiamond).size(markerSize * markerSize * 2))
                .attr('transform', `translate(${x}, ${y})`)
                .attr('fill', event.direction === 'UP' ? '#22c55e' : '#ef4444')
                .attr('stroke', '#ffffff')
                .attr('stroke-width', 1.5)
                .attr('cursor', 'pointer')
                .on('mouseenter', (mouseEvent) => {
                    const rect = containerRef.current.getBoundingClientRect();
                    setHoveredEvent(event);
                    setTooltipPos({
                        x: mouseEvent.clientX - rect.left,
                        y: mouseEvent.clientY - rect.top - 10,
                    });
                })
                .on('mouseleave', () => {
                    setHoveredEvent(null);
                })
                .on('click', () => {
                    onEventClick?.(event);
                });

            // Z-score label
            eventsGroup
                .append('text')
                .attr('x', x)
                .attr('y', y - 15)
                .attr('text-anchor', 'middle')
                .attr('fill', '#e5e7eb')
                .attr('font-size', '10px')
                .attr('font-family', 'JetBrains Mono, monospace')
                .text(`Z:${event.z_score?.toFixed(1)}`);
        });

        // Crosshair
        const crosshairGroup = g.append('g').attr('class', 'crosshair').style('display', 'none');

        crosshairGroup
            .append('line')
            .attr('class', 'crosshair-x')
            .attr('y1', 0)
            .attr('y2', innerHeight)
            .attr('stroke', '#6b7280')
            .attr('stroke-dasharray', '4,4');

        crosshairGroup
            .append('line')
            .attr('class', 'crosshair-y')
            .attr('x1', 0)
            .attr('x2', innerWidth)
            .attr('stroke', '#6b7280')
            .attr('stroke-dasharray', '4,4');

        const priceLabel = crosshairGroup
            .append('text')
            .attr('class', 'price-label')
            .attr('fill', '#e5e7eb')
            .attr('font-size', '11px')
            .attr('font-family', 'JetBrains Mono, monospace');

        // Mouse overlay
        svg
            .append('rect')
            .attr('class', 'overlay')
            .attr('transform', `translate(${margin.left},${margin.top})`)
            .attr('width', innerWidth)
            .attr('height', innerHeight)
            .attr('fill', 'none')
            .attr('pointer-events', 'all')
            .on('mousemove', (event) => {
                const [mx, my] = d3.pointer(event);
                crosshairGroup.style('display', null);
                crosshairGroup.select('.crosshair-x').attr('x1', mx).attr('x2', mx);
                crosshairGroup.select('.crosshair-y').attr('y1', my).attr('y2', my);

                const price = yScale.invert(my);
                priceLabel
                    .attr('x', innerWidth + 5)
                    .attr('y', my + 4)
                    .text(`₹${price.toFixed(2)}`);
            })
            .on('mouseleave', () => {
                crosshairGroup.style('display', 'none');
            });

    }, [data, events, dimensions, innerWidth, innerHeight, margin, onEventClick]);

    return (
        <div ref={containerRef} className="relative w-full h-full min-h-[400px]">
            <svg
                ref={svgRef}
                width={dimensions.width}
                height={dimensions.height}
                className="bg-terminal-panel rounded-lg"
            />

            {/* Event Tooltip */}
            {hoveredEvent && (
                <div
                    ref={tooltipRef}
                    className="chart-tooltip absolute z-50 bg-terminal-bg border border-terminal-border 
                     rounded-lg shadow-xl p-4 max-w-sm animate-fade-in"
                    style={{
                        left: tooltipPos.x,
                        top: tooltipPos.y,
                        transform: 'translate(-50%, -100%)',
                    }}
                >
                    <div className="flex items-center gap-2 mb-2">
                        <span className={`font-mono font-bold ${hoveredEvent.direction === 'UP' ? 'text-candle-green' : 'text-candle-red'
                            }`}>
                            {hoveredEvent.ticker}
                        </span>
                        <span className={`px-2 py-0.5 rounded text-xs font-mono ${Math.abs(hoveredEvent.z_score) > 3 ? 'z-score-extreme' :
                            Math.abs(hoveredEvent.z_score) > 2.5 ? 'z-score-high' : 'z-score-moderate'
                            } border`}>
                            Z: {hoveredEvent.z_score?.toFixed(2)}
                        </span>
                    </div>

                    <p className="text-sm text-terminal-text leading-relaxed">
                        {hoveredEvent.narrative}
                    </p>

                    <div className="mt-2 pt-2 border-t border-terminal-border text-xs text-terminal-muted">
                        {new Date(hoveredEvent.timestamp).toLocaleString()}
                    </div>
                </div>
            )}
        </div>
    );
}

// Memoize to prevent unnecessary re-renders during WebSocket updates
export default memo(CandleChart);
