"""
NSE Corporate Announcements Scraper - BULLETPROOF EDITION
=========================================================
Resilient scraper for NSE India Corporate Filings with:
- Jittered rate limiting to avoid IP blocks
- Graceful fallback when no news found
- Comprehensive error recovery
- Connection pooling and proper cleanup

Returns "Technical Volatility" context when no news is available.
"""

import asyncio
import logging
import re
import random
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field
from urllib.parse import urljoin, quote

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


# NSE Corporate Announcements URL
NSE_BASE_URL = "https://www.nseindia.com"
NSE_ANNOUNCEMENTS_URL = "https://www.nseindia.com/api/corporate-announcements"
NSE_ANNOUNCEMENTS_PAGE = "https://www.nseindia.com/companies-listing/corporate-filings-announcements"

# Request configuration - RESILIENT SETTINGS
REQUEST_TIMEOUT = 8.0  # seconds (increased for slow connections)
MAX_RETRIES = 3
BASE_RETRY_DELAY = 1.5  # seconds
JITTER_MIN = 0.5  # minimum jitter seconds
JITTER_MAX = 2.0  # maximum jitter seconds
MIN_REQUEST_INTERVAL = 1.0  # minimum seconds between requests

# Fake User-Agent headers to avoid NSE firewall blocks
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}


# Company Name to Ticker Symbol Mapping (Nifty 50)
COMPANY_TO_TICKER = {
    # Banks
    "State Bank of India": "SBIN.NS",
    "HDFC Bank Limited": "HDFCBANK.NS",
    "HDFC Bank Ltd": "HDFCBANK.NS",
    "ICICI Bank Limited": "ICICIBANK.NS",
    "ICICI Bank Ltd": "ICICIBANK.NS",
    "Kotak Mahindra Bank Limited": "KOTAKBANK.NS",
    "Kotak Mahindra Bank Ltd": "KOTAKBANK.NS",
    "Axis Bank Limited": "AXISBANK.NS",
    "Axis Bank Ltd": "AXISBANK.NS",
    "IndusInd Bank Limited": "INDUSINDBK.NS",
    "IndusInd Bank Ltd": "INDUSINDBK.NS",
    
    # IT Companies
    "Tata Consultancy Services Limited": "TCS.NS",
    "Tata Consultancy Services Ltd": "TCS.NS",
    "TCS": "TCS.NS",
    "Infosys Limited": "INFY.NS",
    "Infosys Ltd": "INFY.NS",
    "HCL Technologies Limited": "HCLTECH.NS",
    "HCL Technologies Ltd": "HCLTECH.NS",
    "Wipro Limited": "WIPRO.NS",
    "Wipro Ltd": "WIPRO.NS",
    "Tech Mahindra Limited": "TECHM.NS",
    "Tech Mahindra Ltd": "TECHM.NS",
    
    # Conglomerates
    "Reliance Industries Limited": "RELIANCE.NS",
    "Reliance Industries Ltd": "RELIANCE.NS",
    "Larsen & Toubro Limited": "LT.NS",
    "Larsen & Toubro Ltd": "LT.NS",
    "L&T": "LT.NS",
    "ITC Limited": "ITC.NS",
    "ITC Ltd": "ITC.NS",
    
    # Consumer
    "Hindustan Unilever Limited": "HINDUNILVR.NS",
    "Hindustan Unilever Ltd": "HINDUNILVR.NS",
    "HUL": "HINDUNILVR.NS",
    "Asian Paints Limited": "ASIANPAINT.NS",
    "Asian Paints Ltd": "ASIANPAINT.NS",
    "Titan Company Limited": "TITAN.NS",
    "Titan Company Ltd": "TITAN.NS",
    "Nestle India Limited": "NESTLEIND.NS",
    "Nestle India Ltd": "NESTLEIND.NS",
    "Britannia Industries Limited": "BRITANNIA.NS",
    "Britannia Industries Ltd": "BRITANNIA.NS",
    "Tata Consumer Products Limited": "TATACONSUM.NS",
    "Tata Consumer Products Ltd": "TATACONSUM.NS",
    
    # Auto
    "Maruti Suzuki India Limited": "MARUTI.NS",
    "Maruti Suzuki India Ltd": "MARUTI.NS",
    "Tata Motors Limited": "TATAMOTORS.NS",
    "Tata Motors Ltd": "TATAMOTORS.NS",
    "Mahindra & Mahindra Limited": "M&M.NS",
    "Mahindra & Mahindra Ltd": "M&M.NS",
    "M&M": "M&M.NS",
    "Bajaj Auto Limited": "BAJAJ-AUTO.NS",
    "Bajaj Auto Ltd": "BAJAJ-AUTO.NS",
    "Hero MotoCorp Limited": "HEROMOTOCO.NS",
    "Hero MotoCorp Ltd": "HEROMOTOCO.NS",
    "Eicher Motors Limited": "EICHERMOT.NS",
    "Eicher Motors Ltd": "EICHERMOT.NS",
    
    # Pharma
    "Sun Pharmaceutical Industries Limited": "SUNPHARMA.NS",
    "Sun Pharmaceutical Industries Ltd": "SUNPHARMA.NS",
    "Sun Pharma": "SUNPHARMA.NS",
    "Dr. Reddy's Laboratories Limited": "DRREDDY.NS",
    "Dr. Reddy's Laboratories Ltd": "DRREDDY.NS",
    "Dr Reddys": "DRREDDY.NS",
    "Divi's Laboratories Limited": "DIVISLAB.NS",
    "Divi's Laboratories Ltd": "DIVISLAB.NS",
    "Cipla Limited": "CIPLA.NS",
    "Cipla Ltd": "CIPLA.NS",
    "Apollo Hospitals Enterprise Limited": "APOLLOHOSP.NS",
    "Apollo Hospitals Enterprise Ltd": "APOLLOHOSP.NS",
    
    # Telecom
    "Bharti Airtel Limited": "BHARTIARTL.NS",
    "Bharti Airtel Ltd": "BHARTIARTL.NS",
    
    # Metals & Mining
    "JSW Steel Limited": "JSWSTEEL.NS",
    "JSW Steel Ltd": "JSWSTEEL.NS",
    "Tata Steel Limited": "TATASTEEL.NS",
    "Tata Steel Ltd": "TATASTEEL.NS",
    "Hindalco Industries Limited": "HINDALCO.NS",
    "Hindalco Industries Ltd": "HINDALCO.NS",
    "Vedanta Limited": "VEDL.NS",
    "Vedanta Ltd": "VEDL.NS",
    "Coal India Limited": "COALINDIA.NS",
    "Coal India Ltd": "COALINDIA.NS",
    
    # Oil & Gas
    "Oil and Natural Gas Corporation Limited": "ONGC.NS",
    "Oil and Natural Gas Corporation Ltd": "ONGC.NS",
    "ONGC": "ONGC.NS",
    "Bharat Petroleum Corporation Limited": "BPCL.NS",
    "Bharat Petroleum Corporation Ltd": "BPCL.NS",
    "BPCL": "BPCL.NS",
    
    # Power
    "NTPC Limited": "NTPC.NS",
    "NTPC Ltd": "NTPC.NS",
    "Power Grid Corporation of India Limited": "POWERGRID.NS",
    "Power Grid Corporation of India Ltd": "POWERGRID.NS",
    
    # Cement
    "UltraTech Cement Limited": "ULTRACEMCO.NS",
    "UltraTech Cement Ltd": "ULTRACEMCO.NS",
    "Grasim Industries Limited": "GRASIM.NS",
    "Grasim Industries Ltd": "GRASIM.NS",
    
    # Financial Services
    "Bajaj Finance Limited": "BAJFINANCE.NS",
    "Bajaj Finance Ltd": "BAJFINANCE.NS",
    "Bajaj Finserv Limited": "BAJAJFINSV.NS",
    "Bajaj Finserv Ltd": "BAJAJFINSV.NS",
    "HDFC Life Insurance Company Limited": "HDFCLIFE.NS",
    "HDFC Life Insurance Company Ltd": "HDFCLIFE.NS",
    "SBI Life Insurance Company Limited": "SBILIFE.NS",
    "SBI Life Insurance Company Ltd": "SBILIFE.NS",
    
    # Adani Group
    "Adani Enterprises Limited": "ADANIENT.NS",
    "Adani Enterprises Ltd": "ADANIENT.NS",
    "Adani Ports and Special Economic Zone Limited": "ADANIPORTS.NS",
    "Adani Ports and Special Economic Zone Ltd": "ADANIPORTS.NS",
    
    # Agri
    "UPL Limited": "UPL.NS",
    "UPL Ltd": "UPL.NS",
}

# Reverse mapping: Ticker to Company patterns (for flexible matching)
TICKER_TO_PATTERNS = {
    "SBIN.NS": ["state bank", "sbi"],
    "HDFCBANK.NS": ["hdfc bank"],
    "ICICIBANK.NS": ["icici bank"],
    "RELIANCE.NS": ["reliance ind", "ril"],
    "TCS.NS": ["tata consultancy", "tcs"],
    "INFY.NS": ["infosys"],
    "HINDUNILVR.NS": ["hindustan unilever", "hul"],
    "BHARTIARTL.NS": ["bharti airtel", "airtel"],
    "ITC.NS": ["itc limited", "itc ltd"],
    "KOTAKBANK.NS": ["kotak mahindra"],
    "LT.NS": ["larsen", "l&t"],
    "HCLTECH.NS": ["hcl tech"],
    "AXISBANK.NS": ["axis bank"],
    "ASIANPAINT.NS": ["asian paint"],
    "MARUTI.NS": ["maruti suzuki"],
    "SUNPHARMA.NS": ["sun pharma"],
    "TITAN.NS": ["titan company"],
    "ULTRACEMCO.NS": ["ultratech"],
    "BAJFINANCE.NS": ["bajaj finance"],
    "WIPRO.NS": ["wipro"],
}


@dataclass
class CorporateFiling:
    """Represents a single corporate filing/announcement."""
    company_name: str
    ticker: Optional[str]
    subject: str
    timestamp: datetime
    details: str = ""
    category: str = ""
    attachment_url: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "company_name": self.company_name,
            "ticker": self.ticker,
            "subject": self.subject,
            "timestamp": self.timestamp.isoformat(),
            "details": self.details,
            "category": self.category,
            "attachment_url": self.attachment_url
        }
    
    def get_full_text(self) -> str:
        """Get combined text for NLP processing."""
        parts = [self.subject]
        if self.details:
            parts.append(self.details)
        if self.category:
            parts.append(f"Category: {self.category}")
        return " ".join(parts)


class NSEScraper:
    """
    BULLETPROOF Asynchronous scraper for NSE Corporate Announcements.
    
    Features:
    - Session management with cookies
    - JITTERED rate limiting to avoid IP blocks
    - Automatic retry with exponential backoff
    - Graceful fallback when scraping fails
    - Flexible company name matching
    """
    
    def __init__(self):
        """Initialize the scraper."""
        self._client: Optional[httpx.AsyncClient] = None
        self._cookies_initialized = False
        self._last_request_time: Optional[datetime] = None
        self._consecutive_failures = 0
        self._max_consecutive_failures = 5
        
        logger.info("NSEScraper initialized (BULLETPROOF mode)")
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with proper configuration."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(REQUEST_TIMEOUT),
                headers=DEFAULT_HEADERS,
                follow_redirects=True,
                http2=True,
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
            )
            self._cookies_initialized = False
        return self._client
    
    async def _initialize_session(self) -> bool:
        """
        Initialize session by visiting NSE homepage first.
        This sets required cookies for API access.
        """
        if self._cookies_initialized:
            return True
        
        try:
            client = await self._get_client()
            
            # Add jittered delay
            await self._jittered_sleep()
            
            # First visit the main page to get cookies
            response = await client.get(
                NSE_ANNOUNCEMENTS_PAGE,
                headers={**DEFAULT_HEADERS, "Accept": "text/html"}
            )
            
            if response.status_code == 200:
                self._cookies_initialized = True
                self._consecutive_failures = 0
                logger.info("NSE session initialized successfully")
                return True
            else:
                logger.warning(f"Failed to initialize NSE session: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Session initialization error: {e}")
            return False
    
    async def _jittered_sleep(self) -> None:
        """Add jittered delay to avoid rate limiting patterns."""
        jitter = random.uniform(JITTER_MIN, JITTER_MAX)
        await asyncio.sleep(jitter)
    
    async def _rate_limit(self) -> None:
        """Enforce rate limiting between requests with jitter."""
        if self._last_request_time:
            elapsed = (datetime.utcnow() - self._last_request_time).total_seconds()
            if elapsed < MIN_REQUEST_INTERVAL:
                base_wait = MIN_REQUEST_INTERVAL - elapsed
                jitter = random.uniform(0, JITTER_MAX)
                await asyncio.sleep(base_wait + jitter)
            else:
                # Still add some jitter
                await asyncio.sleep(random.uniform(0, JITTER_MIN))
        
        self._last_request_time = datetime.utcnow()
    
    def _match_company_to_ticker(self, company_name: str) -> Optional[str]:
        """
        Match company name to ticker symbol.
        
        Args:
            company_name: Company name from filing
            
        Returns:
            Ticker symbol or None if no match
        """
        # Exact match first
        if company_name in COMPANY_TO_TICKER:
            return COMPANY_TO_TICKER[company_name]
        
        # Normalized match
        normalized = company_name.lower().strip()
        for full_name, ticker in COMPANY_TO_TICKER.items():
            if full_name.lower() in normalized or normalized in full_name.lower():
                return ticker
        
        # Pattern match
        for ticker, patterns in TICKER_TO_PATTERNS.items():
            for pattern in patterns:
                if pattern in normalized:
                    return ticker
        
        return None
    
    def _ticker_to_symbol(self, ticker: str) -> str:
        """Convert full ticker to NSE symbol for API query."""
        # Remove .NS suffix for NSE API
        return ticker.replace(".NS", "").replace(".BO", "")
    
    async def _fetch_with_retry(
        self,
        url: str,
        params: Optional[dict] = None,
        max_retries: int = MAX_RETRIES
    ) -> Optional[dict]:
        """
        Fetch URL with retry logic and jittered backoff - BULLETPROOF.
        
        Args:
            url: URL to fetch
            params: Query parameters
            max_retries: Maximum retry attempts
            
        Returns:
            JSON response or None on failure (NEVER crashes)
        """
        # Check if we've had too many consecutive failures
        if self._consecutive_failures >= self._max_consecutive_failures:
            logger.warning("Too many consecutive failures - backing off")
            await asyncio.sleep(10 + random.uniform(0, 5))
            self._consecutive_failures = 0
        
        try:
            client = await self._get_client()
        except Exception as e:
            logger.error(f"Failed to get HTTP client: {e}")
            return None
        
        for attempt in range(max_retries):
            try:
                await self._rate_limit()
                
                # Ensure session is initialized
                if not self._cookies_initialized:
                    if not await self._initialize_session():
                        logger.warning("Could not initialize session, trying anyway")
                
                response = await client.get(url, params=params)
                
                if response.status_code == 200:
                    self._consecutive_failures = 0
                    # Handle potential encoding issues with compressed responses
                    try:
                        return response.json()
                    except Exception:
                        # Try decoding the raw content manually
                        content = response.content
                        try:
                            import json
                            return json.loads(content.decode('utf-8'))
                        except (UnicodeDecodeError, json.JSONDecodeError):
                            logger.warning(f"Could not decode response for {url}")
                            return None
                            
                elif response.status_code == 401:
                    # Session expired, reinitialize
                    logger.info("Session expired, reinitializing...")
                    self._cookies_initialized = False
                    await self._jittered_sleep()
                    await self._initialize_session()
                    
                elif response.status_code == 429:
                    # Rate limited - exponential backoff with jitter
                    self._consecutive_failures += 1
                    wait_time = BASE_RETRY_DELAY * (2 ** attempt) + random.uniform(1, 3)
                    logger.warning(f"Rate limited (429), waiting {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
                    
                elif response.status_code in (403, 503):
                    # Blocked or service unavailable
                    self._consecutive_failures += 1
                    wait_time = BASE_RETRY_DELAY * (2 ** attempt) + random.uniform(2, 5)
                    logger.warning(f"HTTP {response.status_code}, waiting {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
                    
                else:
                    logger.warning(f"HTTP {response.status_code} for {url}")
                    self._consecutive_failures += 1
                    
            except httpx.TimeoutException:
                self._consecutive_failures += 1
                logger.warning(f"Timeout on attempt {attempt + 1} for {url}")
                await self._jittered_sleep()
                
            except httpx.ConnectError:
                self._consecutive_failures += 1
                logger.warning(f"Connection error on attempt {attempt + 1}")
                await asyncio.sleep(BASE_RETRY_DELAY * (attempt + 1))
                
            except Exception as e:
                self._consecutive_failures += 1
                logger.error(f"Request error on attempt {attempt + 1}: {e}")
                await self._jittered_sleep()
            
            if attempt < max_retries - 1:
                # Jittered exponential backoff
                wait_time = BASE_RETRY_DELAY * (1.5 ** attempt) + random.uniform(0, 1)
                await asyncio.sleep(wait_time)
        
        logger.warning(f"All {max_retries} attempts failed for {url}")
        return None
    
    async def get_latest_filings(
        self,
        ticker: str,
        days: int = 7
    ) -> list[CorporateFiling]:
        """
        Get latest corporate filings for a ticker.
        
        Args:
            ticker: Stock ticker (e.g., 'SBIN.NS' or 'SBIN')
            days: Number of days to look back
            
        Returns:
            List of CorporateFiling objects
        """
        symbol = self._ticker_to_symbol(ticker)
        
        # Calculate date range
        to_date = datetime.utcnow()
        from_date = to_date - timedelta(days=days)
        
        params = {
            "index": "equities",
            "symbol": symbol,
            "from_date": from_date.strftime("%d-%m-%Y"),
            "to_date": to_date.strftime("%d-%m-%Y"),
        }
        
        logger.info(f"Fetching filings for {symbol}")
        
        data = await self._fetch_with_retry(NSE_ANNOUNCEMENTS_URL, params)
        
        if not data:
            logger.warning(f"No data returned for {symbol}")
            return []
        
        filings = []
        
        for item in data if isinstance(data, list) else []:
            try:
                filing = self._parse_filing(item, ticker)
                if filing:
                    filings.append(filing)
            except Exception as e:
                logger.error(f"Error parsing filing: {e}")
                continue
        
        logger.info(f"Found {len(filings)} filings for {symbol}")
        return filings
    
    def _parse_filing(self, item: dict, ticker: str) -> Optional[CorporateFiling]:
        """Parse a single filing from API response."""
        try:
            # Extract fields (NSE API format)
            company_name = item.get("symbol", "") or item.get("company", "")
            subject = item.get("desc", "") or item.get("subject", "")
            
            # Parse timestamp
            date_str = item.get("an_dt", "") or item.get("date", "")
            if date_str:
                try:
                    timestamp = datetime.strptime(date_str, "%d-%b-%Y %H:%M:%S")
                except ValueError:
                    try:
                        timestamp = datetime.strptime(date_str, "%d-%m-%Y")
                    except ValueError:
                        timestamp = datetime.utcnow()
            else:
                timestamp = datetime.utcnow()
            
            # Get additional details
            details = item.get("attchmntText", "") or item.get("details", "")
            category = item.get("smIndustry", "") or item.get("category", "")
            
            # Attachment URL
            attachment = item.get("attchmntFile", "")
            attachment_url = None
            if attachment:
                attachment_url = urljoin(NSE_BASE_URL, f"/api/corporate-announcements-attachments?filename={attachment}")
            
            return CorporateFiling(
                company_name=company_name,
                ticker=ticker if ticker.endswith(".NS") else f"{ticker}.NS",
                subject=subject,
                timestamp=timestamp,
                details=details,
                category=category,
                attachment_url=attachment_url
            )
            
        except Exception as e:
            logger.error(f"Filing parse error: {e}")
            return None
    
    async def get_all_recent_filings(
        self,
        tickers: Optional[list[str]] = None,
        days: int = 3
    ) -> dict[str, list[CorporateFiling]]:
        """
        Get recent filings for multiple tickers.
        
        Args:
            tickers: List of tickers (defaults to Nifty 50)
            days: Days to look back
            
        Returns:
            Dictionary mapping ticker -> list of filings
        """
        if tickers is None:
            tickers = list(set(COMPANY_TO_TICKER.values()))
        
        results = {}
        
        # Process in batches to avoid overwhelming NSE
        batch_size = 5
        for i in range(0, len(tickers), batch_size):
            batch = tickers[i:i + batch_size]
            
            tasks = [self.get_latest_filings(t, days) for t in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for ticker, result in zip(batch, batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Error fetching {ticker}: {result}")
                    results[ticker] = []
                else:
                    results[ticker] = result
            
            # Small delay between batches
            if i + batch_size < len(tickers):
                await asyncio.sleep(1.0)
        
        return results
    
    async def search_filings_by_keyword(
        self,
        keyword: str,
        days: int = 7
    ) -> list[CorporateFiling]:
        """
        Search filings containing a specific keyword.
        
        Args:
            keyword: Search keyword
            days: Days to look back
            
        Returns:
            List of matching filings
        """
        all_filings = await self.get_all_recent_filings(days=days)
        
        keyword_lower = keyword.lower()
        matching = []
        
        for ticker, filings in all_filings.items():
            for filing in filings:
                if (keyword_lower in filing.subject.lower() or 
                    keyword_lower in filing.details.lower()):
                    matching.append(filing)
        
        return matching
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
        logger.info("NSEScraper closed")


# Global scraper instance
_scraper_instance: Optional[NSEScraper] = None


def get_scraper() -> NSEScraper:
    """Get or create global scraper instance."""
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = NSEScraper()
    return _scraper_instance


async def get_latest_filings(ticker: str, days: int = 7) -> list[dict]:
    """
    Convenience function to get latest filings for a ticker - SAFE.
    
    Args:
        ticker: Stock ticker symbol
        days: Days to look back
        
    Returns:
        List of filing dictionaries (empty list on error, NEVER crashes)
    """
    try:
        scraper = get_scraper()
        filings = await scraper.get_latest_filings(ticker, days)
        return [f.to_dict() for f in filings]
    except Exception as e:
        logger.error(f"Error getting filings for {ticker}: {e}")
        return []


# Default fallback text when no filings are found
NO_NEWS_FALLBACK = """No specific corporate announcements found for this ticker in the past week. 
Price movement appears to be driven by technical factors, market sentiment, or broader sectoral trends 
rather than company-specific news. This is classified as technical volatility."""


async def get_filing_text_for_ticker(ticker: str, days: int = 7) -> str:
    """
    Get combined filing text for NLP processing - BULLETPROOF.
    
    CRITICAL: Returns meaningful fallback text when no news is found.
    This prevents Gemini from hallucinating fake news.
    
    Args:
        ticker: Stock ticker symbol
        days: Days to look back
        
    Returns:
        Combined text from filings OR "Technical Volatility" fallback
    """
    try:
        scraper = get_scraper()
        filings = await scraper.get_latest_filings(ticker, days)
        
        if not filings:
            logger.info(f"No filings found for {ticker} - using technical volatility fallback")
            return NO_NEWS_FALLBACK
        
        # Combine all filing texts, most recent first
        texts = [f.get_full_text() for f in sorted(
            filings, 
            key=lambda x: x.timestamp, 
            reverse=True
        )]
        
        # Filter out empty texts
        texts = [t for t in texts if t and t.strip()]
        
        if not texts:
            logger.info(f"Filings found but empty for {ticker} - using fallback")
            return NO_NEWS_FALLBACK
        
        # Limit to most recent filings to avoid context overflow
        combined = "\n\n".join(texts[:5])
        
        if len(combined) < 20:  # Too short to be meaningful
            return NO_NEWS_FALLBACK
        
        return combined
        
    except Exception as e:
        logger.error(f"Error getting filing text for {ticker}: {e}")
        return NO_NEWS_FALLBACK
