"""
MarketLens News Aggregator
==========================
Multi-source news aggregation for comprehensive market coverage.
Sources:
  1. NSE India - Official corporate filings
  2. Google News RSS - General news coverage
  3. MoneyControl RSS - Financial news
  4. Economic Times RSS - Business news
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any
from urllib.parse import quote_plus

import httpx
import feedparser  # type: ignore

# Import company data from centralized module
from data.companies import get_company_keywords, get_search_query, get_company_name

from services.nse_scraper import get_scraper

logger = logging.getLogger(__name__)


@dataclass
class NewsArticle:
    """Normalized news article from any source"""
    title: str
    source: str
    url: str
    published: Optional[datetime]
    content: str
    ticker: str


class NewsAggregator:
    """
    Aggregates news from multiple sources for comprehensive market coverage.
    Uses company data from centralized database (no hardcoding).
    """
    
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._source_stats = {
            "nse_filings": {"success": 0, "failed": 0},
            "google_news": {"success": 0, "failed": 0},
            "moneycontrol": {"success": 0, "failed": 0},
            "economic_times": {"success": 0, "failed": 0},
        }
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(15.0),
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                follow_redirects=True,
            )
        return self._client
    
    async def get_all_news(
        self, 
        ticker: str, 
        max_articles: int = 10
    ) -> tuple[list[NewsArticle], dict]:
        """
        Fetch news from all available sources concurrently.
        
        Args:
            ticker: Stock ticker (e.g., "RELIANCE.NS")
            max_articles: Maximum articles to return
            
        Returns:
            Tuple of (list of articles, source statistics)
        """
        # Fetch from all sources concurrently
        results = await asyncio.gather(
            self._fetch_nse_filings(ticker),
            self._fetch_google_news(ticker),
            self._fetch_moneycontrol(ticker),
            self._fetch_economic_times(ticker),
            return_exceptions=True,
        )
        
        all_articles: list[NewsArticle] = []
        sources_used = []
        
        source_names = ["nse_filings", "google_news", "moneycontrol", "economic_times"]
        
        for i, result in enumerate(results):
            source = source_names[i]
            if isinstance(result, Exception):
                logger.warning(f"[{source}] Failed: {result}")
                self._source_stats[source]["failed"] += 1
            elif result and isinstance(result, list):
                all_articles.extend(result)  # type: ignore[arg-type]
                sources_used.append(source)
                self._source_stats[source]["success"] += 1
            else:
                self._source_stats[source]["failed"] += 1
        
        # Deduplicate and sort by relevance
        unique_articles = self._deduplicate_articles(all_articles)
        unique_articles = unique_articles[:max_articles]
        
        return unique_articles, {
            "sources_used": sources_used,
            "total_fetched": len(all_articles),
            "after_dedup": len(unique_articles),
            "stats": self._source_stats.copy(),
        }
    
    async def _fetch_nse_filings(self, ticker: str) -> list[NewsArticle]:
        """Fetch from NSE India corporate filings (existing scraper)"""
        try:
            scraper = get_scraper()
            filings = await scraper.get_latest_filings(ticker, days=7)
            
            if not filings:
                return []
            
            articles = []
            for filing in filings[:5]:  # Limit to 5 filings
                articles.append(NewsArticle(
                    title=filing.subject or "NSE Filing",
                    source="NSE India",
                    url=filing.attachment_url or "",
                    published=filing.timestamp,
                    content=filing.subject or "",
                    ticker=ticker,
                ))
            return articles
        except Exception as e:
            logger.warning(f"[NSE] Error fetching filings for {ticker}: {e}")
            return []
    
    def _parse_feed_entry(self, entry: Any, ticker: str, source: str) -> Optional[NewsArticle]:
        """Safely parse a feedparser entry into a NewsArticle"""
        try:
            title = str(getattr(entry, 'title', '')) or 'Untitled'
            link = str(getattr(entry, 'link', '')) or ''
            summary = str(entry.get('summary', '')) if hasattr(entry, 'get') else ''
            
            pub_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    parsed = entry.published_parsed
                    pub_date = datetime(
                        int(parsed[0]), int(parsed[1]), int(parsed[2]),
                        int(parsed[3]), int(parsed[4]), int(parsed[5])
                    )
                except (TypeError, ValueError, IndexError):
                    pass
            
            return NewsArticle(
                title=title,
                source=source,
                url=link,
                published=pub_date,
                content=summary or title,
                ticker=ticker,
            )
        except Exception:
            return None

    async def _fetch_google_news(self, ticker: str) -> list[NewsArticle]:
        """Fetch from Google News RSS"""
        try:
            search_query = get_search_query(ticker)
            url = f"https://news.google.com/rss/search?q={quote_plus(search_query)}&hl=en-IN&gl=IN&ceid=IN:en"
            
            client = await self._get_client()
            response = await client.get(url)
            response.raise_for_status()
            
            feed = feedparser.parse(response.text)
            articles = []
            
            for entry in feed.entries[:5]:
                article = self._parse_feed_entry(entry, ticker, "Google News")
                if article:
                    articles.append(article)
            return articles
        except Exception as e:
            logger.warning(f"[Google News] Error for {ticker}: {e}")
            return []
    
    async def _fetch_moneycontrol(self, ticker: str) -> list[NewsArticle]:
        """Fetch from MoneyControl RSS"""
        try:
            keywords = get_company_keywords(ticker)
            
            # MoneyControl market news RSS
            url = "https://www.moneycontrol.com/rss/latestnews.xml"
            
            client = await self._get_client()
            response = await client.get(url)
            response.raise_for_status()
            
            feed = feedparser.parse(response.text)
            articles = []
            
            # Filter entries by company keywords
            for entry in feed.entries:
                title_str = str(getattr(entry, 'title', '')) or ''
                summary_str = str(entry.get('summary', '')) if hasattr(entry, 'get') else ''
                title_lower = title_str.lower()
                summary_lower = summary_str.lower()
                
                # Check if any keyword matches
                if any(kw in title_lower or kw in summary_lower for kw in keywords):
                    article = self._parse_feed_entry(entry, ticker, "MoneyControl")
                    if article:
                        articles.append(article)
                    
                    if len(articles) >= 3:  # Limit filtered results
                        break
            
            return articles
        except Exception as e:
            logger.warning(f"[MoneyControl] Error for {ticker}: {e}")
            return []
    
    async def _fetch_economic_times(self, ticker: str) -> list[NewsArticle]:
        """Fetch from Economic Times RSS"""
        try:
            keywords = get_company_keywords(ticker)
            
            # Economic Times market news RSS
            url = "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"
            
            client = await self._get_client()
            response = await client.get(url)
            response.raise_for_status()
            
            feed = feedparser.parse(response.text)
            articles = []
            
            # Filter entries by company keywords
            for entry in feed.entries:
                title_str = str(getattr(entry, 'title', '')) or ''
                summary_str = str(entry.get('summary', '')) if hasattr(entry, 'get') else ''
                title_lower = title_str.lower()
                summary_lower = summary_str.lower()
                
                if any(kw in title_lower or kw in summary_lower for kw in keywords):
                    article = self._parse_feed_entry(entry, ticker, "Economic Times")
                    if article:
                        articles.append(article)
                    
                    if len(articles) >= 3:
                        break
            
            return articles
        except Exception as e:
            logger.warning(f"[Economic Times] Error for {ticker}: {e}")
            return []
    
    def _parse_nse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse NSE filing date format"""
        if not date_str:
            return None
        try:
            # NSE uses format like "06-Feb-2026"
            return datetime.strptime(date_str, "%d-%b-%Y")
        except ValueError:
            return None
    
    def _deduplicate_articles(self, articles: list[NewsArticle]) -> list[NewsArticle]:
        """Remove duplicate articles based on title similarity"""
        if not articles:
            return []
        
        seen_titles = set()
        unique = []
        
        for article in articles:
            # Normalize title for comparison
            normalized = re.sub(r'[^a-z0-9]', '', article.title.lower())
            # Use first 50 chars as signature
            signature = normalized[:50]
            
            if signature not in seen_titles:
                seen_titles.add(signature)
                unique.append(article)
        
        # Sort by published date (newest first)
        unique.sort(key=lambda a: a.published or datetime.min, reverse=True)
        return unique
    
    def format_for_llm(self, articles: list[NewsArticle]) -> str:
        """Format articles for LLM prompt"""
        if not articles:
            return "No recent news available."
        
        lines = []
        for i, article in enumerate(articles[:5], 1):
            pub_str = ""
            if article.published:
                pub_str = f" ({article.published.strftime('%Y-%m-%d')})"
            lines.append(f"{i}. [{article.source}]{pub_str}: {article.title}")
        
        return "\n".join(lines)
    
    def get_stats(self) -> dict:
        """Get aggregator statistics"""
        return self._source_stats.copy()
    
    async def close(self):
        """Close HTTP client"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()


# Singleton instance
_aggregator: Optional[NewsAggregator] = None


def get_news_aggregator() -> NewsAggregator:
    """Get singleton news aggregator instance"""
    global _aggregator
    if _aggregator is None:
        _aggregator = NewsAggregator()
    return _aggregator
