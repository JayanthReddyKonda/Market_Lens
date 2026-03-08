"""
MarketLens Filings Router
=========================
REST endpoints for NSE corporate filings data.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from services.nse_scraper import get_scraper, get_latest_filings
from services.market_data import MarketDataService

router = APIRouter(prefix="/api/filings", tags=["filings"])

# Service instance
market_data_service = MarketDataService()


@router.get("/{ticker}")
async def get_ticker_filings(
    ticker: str,
    days: int = Query(default=7, ge=1, le=30, description="Days to look back")
):
    """
    Get latest corporate filings for a ticker.
    
    Args:
        ticker: Stock ticker symbol (e.g., 'SBIN' or 'SBIN.NS')
        days: Number of days to look back (default: 7)
    """
    normalized = market_data_service.normalize_ticker(ticker)
    
    try:
        filings = await get_latest_filings(normalized, days)
        
        return {
            "ticker": normalized,
            "filings": filings,
            "count": len(filings),
            "days_searched": days
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching filings: {str(e)}"
        )


@router.get("/search/keyword")
async def search_filings_by_keyword(
    keyword: str = Query(..., min_length=2, description="Search keyword"),
    days: int = Query(default=7, ge=1, le=30)
):
    """
    Search filings across all tickers by keyword.
    
    Args:
        keyword: Search keyword
        days: Days to look back
    """
    scraper = get_scraper()
    
    try:
        filings = await scraper.search_filings_by_keyword(keyword, days)
        
        return {
            "keyword": keyword,
            "filings": [f.to_dict() for f in filings],
            "count": len(filings),
            "days_searched": days
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search error: {str(e)}"
        )


@router.get("/batch/recent")
async def get_recent_filings_batch(
    tickers: str = Query(..., description="Comma-separated ticker list"),
    days: int = Query(default=3, ge=1, le=14)
):
    """
    Get recent filings for multiple tickers.
    
    Args:
        tickers: Comma-separated list of tickers
        days: Days to look back
    """
    ticker_list = [t.strip() for t in tickers.split(",") if t.strip()]
    
    if not ticker_list:
        raise HTTPException(status_code=400, detail="No tickers provided")
    
    if len(ticker_list) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 tickers allowed")
    
    normalized = [market_data_service.normalize_ticker(t) for t in ticker_list]
    
    scraper = get_scraper()
    
    try:
        results = await scraper.get_all_recent_filings(normalized, days)
        
        return {
            "results": {
                ticker: [f.to_dict() for f in filings]
                for ticker, filings in results.items()
            },
            "tickers_requested": len(normalized),
            "days_searched": days
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Batch fetch error: {str(e)}"
        )
