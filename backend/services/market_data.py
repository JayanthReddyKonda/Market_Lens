"""
MarketLens Market Data Service
==============================
Fetches market data from yfinance for NSE/BSE stocks.
Implements caching and rate limiting for production use.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from functools import lru_cache
import pandas as pd
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


# NSE/BSE Top 50 Tickers (with .NS suffix for yfinance)
# Note: TATAMOTORS.NS removed - delisted/unavailable on Yahoo Finance
NSE_TOP_50 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
    "HINDUNILVR.NS", "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "KOTAKBANK.NS",
    "LT.NS", "HCLTECH.NS", "AXISBANK.NS", "ASIANPAINT.NS", "MARUTI.NS",
    "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS", "BAJFINANCE.NS", "WIPRO.NS",
    "ONGC.NS", "NTPC.NS", "NESTLEIND.NS", "POWERGRID.NS",
    "M&M.NS", "JSWSTEEL.NS", "TATASTEEL.NS", "ADANIENT.NS", "ADANIPORTS.NS",
    "COALINDIA.NS", "TECHM.NS", "HDFCLIFE.NS", "BAJAJFINSV.NS", "GRASIM.NS",
    "DRREDDY.NS", "DIVISLAB.NS", "BRITANNIA.NS", "CIPLA.NS", "EICHERMOT.NS",
    "BPCL.NS", "INDUSINDBK.NS", "APOLLOHOSP.NS", "TATACONSUM.NS", "SBILIFE.NS",
    "HINDALCO.NS", "UPL.NS", "HEROMOTOCO.NS", "BAJAJ-AUTO.NS", "VEDL.NS"
]


class MarketDataService:
    """
    Service for fetching and caching market data.
    
    Uses yfinance with thread pool for concurrent fetching.
    Implements in-memory caching with TTL.
    """
    
    CACHE_TTL_SECONDS = 60  # 1 minute cache
    DEFAULT_PERIOD = "60d"  # 60 days of history
    MAX_WORKERS = 10  # Thread pool size
    
    def __init__(self):
        """Initialize the market data service."""
        self._cache: dict[str, tuple[pd.DataFrame, datetime]] = {}
        self._executor = ThreadPoolExecutor(max_workers=self.MAX_WORKERS)
        logger.info(f"MarketDataService initialized with {self.MAX_WORKERS} workers")
    
    def _is_cache_valid(self, ticker: str) -> bool:
        """Check if cached data is still valid."""
        if ticker not in self._cache:
            return False
        _, timestamp = self._cache[ticker]
        return (datetime.utcnow() - timestamp).total_seconds() < self.CACHE_TTL_SECONDS
    
    def _fetch_ticker_sync(self, ticker: str, period: str) -> Optional[pd.DataFrame]:
        """
        Synchronously fetch data for a single ticker.
        
        Args:
            ticker: Stock ticker (e.g., 'RELIANCE.NS')
            period: Data period (e.g., '60d')
            
        Returns:
            DataFrame with OHLCV data or None on error
        """
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)
            
            if df.empty:
                logger.warning(f"No data returned for {ticker}")
                return None
            
            # Clean the dataframe
            df = df[["Open", "High", "Low", "Close", "Volume"]]
            df.index = pd.to_datetime(df.index).tz_localize(None)
            
            logger.debug(f"Fetched {len(df)} rows for {ticker}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching {ticker}: {e}")
            return None
    
    async def fetch_ticker(
        self,
        ticker: str,
        period: str = DEFAULT_PERIOD,
        use_cache: bool = True
    ) -> Optional[pd.DataFrame]:
        """
        Async fetch market data for a ticker.
        
        Args:
            ticker: Stock ticker symbol
            period: Historical period
            use_cache: Whether to use cached data
            
        Returns:
            DataFrame with OHLCV data
        """
        # Check cache first
        if use_cache and self._is_cache_valid(ticker):
            logger.debug(f"Cache hit for {ticker}")
            return self._cache[ticker][0]
        
        # Fetch in thread pool (yfinance is blocking)
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            self._executor,
            self._fetch_ticker_sync,
            ticker,
            period
        )
        
        if df is not None:
            self._cache[ticker] = (df, datetime.utcnow())
        
        return df
    
    async def fetch_multiple(
        self,
        tickers: list[str],
        period: str = DEFAULT_PERIOD
    ) -> dict[str, pd.DataFrame]:
        """
        Fetch data for multiple tickers concurrently.
        
        Args:
            tickers: List of ticker symbols
            period: Historical period
            
        Returns:
            Dictionary mapping ticker -> DataFrame
        """
        tasks = [self.fetch_ticker(t, period) for t in tickers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        data = {}
        for ticker, result in zip(tickers, results):
            if isinstance(result, Exception):
                logger.error(f"Error fetching {ticker}: {result}")
                continue
            if result is not None:
                data[ticker] = result
        
        logger.info(f"Fetched data for {len(data)}/{len(tickers)} tickers")
        return data
    
    async def fetch_multiple_polite(
        self,
        tickers: list[str],
        period: str = DEFAULT_PERIOD,
        delay_seconds: float = 0.5
    ) -> dict[str, pd.DataFrame]:
        """
        Fetch data for multiple tickers with rate limiting.
        
        Adds delay between requests to avoid being blocked by yfinance/Yahoo.
        
        Args:
            tickers: List of ticker symbols
            period: Historical period
            delay_seconds: Delay between each request (default: 0.5s)
            
        Returns:
            Dictionary mapping ticker -> DataFrame
        """
        data = {}
        
        for i, ticker in enumerate(tickers):
            try:
                df = await self.fetch_ticker(ticker, period)
                if df is not None:
                    data[ticker] = df
                else:
                    logger.warning(f"No data for {ticker} - skipping")
            except Exception as e:
                logger.error(f"Error fetching {ticker}: {e}")
            
            # Add delay between requests (except after last one)
            if i < len(tickers) - 1:
                await asyncio.sleep(delay_seconds)
        
        logger.info(f"Politely fetched data for {len(data)}/{len(tickers)} tickers")
        return data
    
    async def fetch_nse_top_50(self) -> dict[str, pd.DataFrame]:
        """
        Fetch data for all NSE Top 50 stocks.
        
        Returns:
            Dictionary mapping ticker -> DataFrame
        """
        return await self.fetch_multiple(NSE_TOP_50)
    
    def get_close_prices(self, df: pd.DataFrame) -> pd.Series:
        """
        Extract close prices from OHLCV DataFrame.
        
        Args:
            df: OHLCV DataFrame
            
        Returns:
            Series of close prices
        """
        if "Close" not in df.columns:
            raise ValueError("DataFrame missing 'Close' column")
        return df["Close"]
    
    async def get_current_price(self, ticker: str) -> Optional[float]:
        """
        Get the most recent price for a ticker.
        
        Args:
            ticker: Stock ticker symbol
            
        Returns:
            Current price or None
        """
        df = await self.fetch_ticker(ticker, period="5d")
        if df is None or df.empty:
            return None
        return float(df["Close"].iloc[-1])
    
    async def get_ohlcv_for_chart(
        self,
        ticker: str,
        days: int = 90
    ) -> Optional[list[dict]]:
        """
        Get OHLCV data formatted for frontend chart.
        
        Args:
            ticker: Stock ticker symbol
            days: Number of days of history
            
        Returns:
            List of OHLCV dictionaries
        """
        df = await self.fetch_ticker(ticker, period=f"{days}d")
        if df is None or df.empty:
            return None
        
        records = []
        for idx, row in df.iterrows():
            records.append({
                "date": idx.isoformat(),
                "open": round(row["Open"], 2),
                "high": round(row["High"], 2),
                "low": round(row["Low"], 2),
                "close": round(row["Close"], 2),
                "volume": int(row["Volume"])
            })
        
        return records
    
    @staticmethod
    def normalize_ticker(ticker: str) -> str:
        """
        Normalize ticker to yfinance format.
        
        Args:
            ticker: Raw ticker symbol
            
        Returns:
            Normalized ticker with .NS suffix
        """
        ticker = ticker.upper().strip()
        if not ticker.endswith((".NS", ".BO")):
            ticker = f"{ticker}.NS"
        return ticker
    
    def clear_cache(self, ticker: Optional[str] = None) -> None:
        """
        Clear cached data.
        
        Args:
            ticker: Specific ticker to clear, or None for all
        """
        if ticker:
            self._cache.pop(ticker, None)
            logger.info(f"Cleared cache for {ticker}")
        else:
            self._cache.clear()
            logger.info("Cleared all cache")
    
    def __del__(self):
        """Cleanup thread pool on deletion."""
        self._executor.shutdown(wait=False)
