"""
MarketLens Background Poller Service
====================================
30-second polling loop for NSE/BSE Top 50 monitoring.
Uses FastAPI BackgroundTasks for non-blocking execution.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, Callable
from contextlib import asynccontextmanager

from logic.anomaly_detector import AnomalyDetector
from services.market_data import MarketDataService, NSE_TOP_50
from services.nlp_pipeline import HybridNLPPipeline
from services.websocket_manager import WebSocketManager
from services.nse_scraper import get_scraper, get_filing_text_for_ticker
from services.news_aggregator import get_news_aggregator
from models.database import SessionLocal
from models.entities import MarketEventEntity
from data.companies import get_company_name

logger = logging.getLogger(__name__)

# Global alert memory - prevents duplicate notifications
# Key: "TICKER:DIRECTION:DATE" -> Value: last_alert_time
SENT_ALERTS: dict[str, datetime] = {}
ALERT_COOLDOWN_HOURS = 0.5  # 30 minutes cooldown (for demo)


def _get_alert_key(ticker: str, direction: str) -> str:
    """Generate unique key for alert deduplication."""
    today = datetime.utcnow().strftime("%Y-%m-%d")
    return f"{ticker}:{direction}:{today}"


def _should_send_alert(ticker: str, direction: str) -> bool:
    """Check if we should send an alert (respects cooldown)."""
    key = _get_alert_key(ticker, direction)
    now = datetime.utcnow()
    
    if key in SENT_ALERTS:
        last_sent = SENT_ALERTS[key]
        hours_since = (now - last_sent).total_seconds() / 3600
        if hours_since < ALERT_COOLDOWN_HOURS:
            logger.info(f"Skipping duplicate alert for {ticker} ({direction}) - sent {hours_since:.1f}h ago")
            return False
    
    return True


def _mark_alert_sent(ticker: str, direction: str) -> None:
    """Record that an alert was sent."""
    key = _get_alert_key(ticker, direction)
    SENT_ALERTS[key] = datetime.utcnow()
    
    # Cleanup old entries (older than 24 hours)
    cutoff = datetime.utcnow() - timedelta(hours=24)
    to_remove = [k for k, v in SENT_ALERTS.items() if v < cutoff]
    for k in to_remove:
        del SENT_ALERTS[k]


class BackgroundPoller:
    """
    Background service for continuous market monitoring.
    
    Features:
    - 30-second polling interval with ticker batching
    - Anomaly detection on each tick
    - Real-time WebSocket alerts (with deduplication)
    - Database persistence
    """
    
    POLL_INTERVAL = 30  # seconds (faster for demo)
    HEARTBEAT_INTERVAL = 25  # seconds
    BATCH_SIZE = 25  # Tickers per batch (all 50 checked every minute)
    
    def __init__(
        self,
        ws_manager: WebSocketManager,
        tickers: Optional[list[str]] = None
    ):
        """
        Initialize the background poller.
        
        Args:
            ws_manager: WebSocket manager for broadcasting alerts
            tickers: List of tickers to monitor (defaults to NSE_TOP_50)
        """
        self.ws_manager = ws_manager
        self.tickers = tickers or NSE_TOP_50
        
        # Services
        self.market_data = MarketDataService()
        self.anomaly_detector = AnomalyDetector()
        self.nlp_pipeline = HybridNLPPipeline()
        
        # State
        self._running = False
        self._poll_task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._current_batch_index = 0  # Round-robin batch tracking
        
        logger.info(f"BackgroundPoller initialized for {len(self.tickers)} tickers (batch size: {self.BATCH_SIZE})")
    
    @property
    def is_running(self) -> bool:
        """Check if poller is currently running."""
        return self._running
    
    async def start(self) -> None:
        """Start the background polling loop."""
        if self._running:
            logger.warning("Poller already running")
            return
        
        self._running = True
        self._poll_task = asyncio.create_task(self._polling_loop())
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        logger.info("Background poller started")
    
    async def stop(self) -> None:
        """Stop the background polling loop."""
        if not self._running:
            return
        
        self._running = False
        
        # Cancel tasks
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Background poller stopped")
    
    async def _polling_loop(self) -> None:
        """Main polling loop - runs every 60 seconds."""
        logger.info("Starting polling loop")
        
        while self._running:
            try:
                await self._poll_cycle()
            except Exception as e:
                logger.error(f"Polling cycle error: {e}", exc_info=True)
            
            # Wait for next cycle
            await asyncio.sleep(self.POLL_INTERVAL)
    
    async def _heartbeat_loop(self) -> None:
        """Heartbeat loop - sends periodic heartbeats to WebSocket clients."""
        while self._running:
            try:
                await self.ws_manager.broadcast_heartbeat()
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
            
            await asyncio.sleep(self.HEARTBEAT_INTERVAL)
    
    def _get_current_batch(self) -> list[str]:
        """Get the current batch of tickers (round-robin)."""
        start = self._current_batch_index * self.BATCH_SIZE
        end = start + self.BATCH_SIZE
        batch = self.tickers[start:end]
        
        # Advance to next batch (wrap around)
        self._current_batch_index = (self._current_batch_index + 1) % (
            (len(self.tickers) + self.BATCH_SIZE - 1) // self.BATCH_SIZE
        )
        
        return batch
    
    async def _poll_cycle(self) -> None:
        """Execute a single polling cycle (processes one batch of tickers)."""
        cycle_start = datetime.utcnow()
        
        # Get current batch of tickers
        batch = self._get_current_batch()
        logger.info(f"Poll cycle started - processing batch of {len(batch)} tickers: {batch[:3]}...")
        
        # Fetch market data with rate limiting
        market_data = await self.market_data.fetch_multiple_polite(batch)
        
        if not market_data:
            logger.warning("No market data fetched in this cycle")
            return
        
        # Build price series dict
        price_data = {
            ticker: self.market_data.get_close_prices(df)
            for ticker, df in market_data.items()
        }
        
        # Batch anomaly detection
        anomalies = self.anomaly_detector.batch_detect(price_data)
        
        # Filter out recently-alerted anomalies
        new_anomalies = [
            a for a in anomalies 
            if _should_send_alert(a.ticker, a.direction)
        ]
        
        logger.info(f"Detected {len(anomalies)} anomalies, {len(new_anomalies)} are new (not in cooldown)")
        
        # Process each NEW anomaly
        for anomaly in new_anomalies:
            await self._process_anomaly(anomaly)
            _mark_alert_sent(anomaly.ticker, anomaly.direction)
        
        cycle_duration = (datetime.utcnow() - cycle_start).total_seconds()
        logger.info(f"Poll cycle completed in {cycle_duration:.2f}s")
    
    async def _process_anomaly(self, anomaly) -> None:
        """
        Process a detected anomaly.
        
        - Fetch news from multiple sources (NSE, Google, MoneyControl, ET)
        - Generate narrative via NLP pipeline
        - Store in database
        - Broadcast via WebSocket
        """
        try:
            # Fetch news from multiple sources
            company_name = get_company_name(anomaly.ticker)
            logger.info(f"Fetching news for {anomaly.ticker} ({company_name})")
            
            # Use news aggregator for comprehensive coverage
            aggregator = get_news_aggregator()
            articles, news_stats = await aggregator.get_all_news(anomaly.ticker, max_articles=5)
            
            if articles:
                # Format articles for LLM context
                filing_text = aggregator.format_for_llm(articles)
                logger.info(
                    f"Found {news_stats['total_fetched']} articles from {news_stats['sources_used']} "
                    f"for {anomaly.ticker}"
                )
            else:
                # Fallback to NSE-only filings
                filing_text = await get_filing_text_for_ticker(anomaly.ticker, days=7)
                if not filing_text:
                    logger.info(f"No recent news found for {anomaly.ticker}")
            
            # Generate narrative with filing context
            entities, narrative = await self.nlp_pipeline.process(
                ticker=anomaly.ticker,
                z_score=anomaly.z_score,
                price=anomaly.current_price,
                direction=anomaly.direction,
                delta_percent=anomaly.delta_percent,
                filing_text=filing_text  # Now populated by NSE scraper
            )
            
            # Store in database
            async with SessionLocal() as session:
                event = MarketEventEntity(
                    ticker=anomaly.ticker,
                    timestamp=anomaly.timestamp,
                    price=anomaly.current_price,
                    z_score=anomaly.z_score,
                    summary=narrative,
                    spacy_entities=entities.to_dict(),
                    direction=anomaly.direction,
                    delta_percent=anomaly.delta_percent,
                    rolling_mean=anomaly.rolling_mean,
                    rolling_std=anomaly.rolling_std,
                    source_filing=filing_text[:2000] if filing_text else None,
                    is_active=True
                )
                session.add(event)
                await session.commit()
                
                logger.info(f"Stored anomaly event for {anomaly.ticker}")
            
            # Broadcast to WebSocket clients (use anomaly timestamp for consistency)
            await self.ws_manager.broadcast_alert(
                ticker=anomaly.ticker,
                z_score=anomaly.z_score,
                narrative=narrative,
                price=anomaly.current_price,
                direction=anomaly.direction,
                delta_percent=anomaly.delta_percent,
                entities=entities.to_dict(),
                timestamp=anomaly.timestamp
            )
            
        except Exception as e:
            logger.error(f"Error processing anomaly for {anomaly.ticker}: {e}")
    
    async def force_poll(self) -> dict:
        """
        Force an immediate poll cycle (for manual triggers).
        
        Returns:
            Summary of poll results
        """
        logger.info("Force poll triggered")
        
        cycle_start = datetime.utcnow()
        market_data = await self.market_data.fetch_multiple(self.tickers)
        
        price_data = {
            ticker: self.market_data.get_close_prices(df)
            for ticker, df in market_data.items()
        }
        
        anomalies = self.anomaly_detector.batch_detect(price_data)
        
        for anomaly in anomalies:
            await self._process_anomaly(anomaly)
        
        return {
            "timestamp": cycle_start.isoformat(),
            "tickers_checked": len(market_data),
            "anomalies_found": len(anomalies),
            "anomaly_tickers": [a.ticker for a in anomalies]
        }


# Global poller instance (initialized in main.py lifespan)
_poller_instance: Optional[BackgroundPoller] = None


def get_poller() -> Optional[BackgroundPoller]:
    """Get the global poller instance."""
    return _poller_instance


def set_poller(poller: BackgroundPoller) -> None:
    """Set the global poller instance."""
    global _poller_instance
    _poller_instance = poller
