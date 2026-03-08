"""
MarketLens Market Data Router
=============================
REST endpoints for market data and chart data.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from services.market_data import MarketDataService, NSE_TOP_50

router = APIRouter(prefix="/api/market", tags=["market"])

# Service instance
market_data_service = MarketDataService()


@router.get("/tickers")
async def get_available_tickers():
    """Get list of monitored NSE Top 50 tickers."""
    return {
        "tickers": NSE_TOP_50,
        "count": len(NSE_TOP_50),
        "exchange": "NSE"
    }


@router.get("/price/{ticker}")
async def get_current_price(ticker: str):
    """
    Get current price for a ticker.
    
    Args:
        ticker: Stock ticker symbol
    """
    normalized = market_data_service.normalize_ticker(ticker)
    price = await market_data_service.get_current_price(normalized)
    
    if price is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unable to fetch price for {ticker}"
        )
    
    return {
        "ticker": normalized,
        "price": round(price, 2),
        "currency": "INR"
    }


@router.get("/ohlcv/{ticker}")
async def get_ohlcv_data(
    ticker: str,
    days: int = Query(default=90, ge=7, le=365)
):
    """
    Get OHLCV data for charting.
    
    Args:
        ticker: Stock ticker symbol
        days: Number of days of history
    """
    normalized = market_data_service.normalize_ticker(ticker)
    data = await market_data_service.get_ohlcv_for_chart(normalized, days)
    
    if data is None:
        raise HTTPException(
            status_code=404,
            detail=f"No data available for {ticker}"
        )
    
    return {
        "ticker": normalized,
        "data": data,
        "count": len(data)
    }


@router.get("/batch")
async def get_batch_prices(
    tickers: str = Query(..., description="Comma-separated ticker list")
):
    """
    Get prices for multiple tickers.
    
    Args:
        tickers: Comma-separated list of tickers
    """
    ticker_list = [t.strip() for t in tickers.split(",") if t.strip()]
    
    if not ticker_list:
        raise HTTPException(status_code=400, detail="No tickers provided")
    
    if len(ticker_list) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 tickers allowed")
    
    # Normalize and fetch
    normalized = [market_data_service.normalize_ticker(t) for t in ticker_list]
    data = await market_data_service.fetch_multiple(normalized)
    
    prices = {}
    for ticker, df in data.items():
        if not df.empty:
            prices[ticker] = round(float(df["Close"].iloc[-1]), 2)
    
    return {
        "prices": prices,
        "count": len(prices),
        "requested": len(ticker_list)
    }


@router.post("/cache/clear")
async def clear_cache(ticker: Optional[str] = None):
    """
    Clear market data cache.
    
    Args:
        ticker: Specific ticker to clear, or all if None
    """
    if ticker:
        normalized = market_data_service.normalize_ticker(ticker)
        market_data_service.clear_cache(normalized)
        return {"status": "cleared", "ticker": normalized}
    else:
        market_data_service.clear_cache()
        return {"status": "cleared", "ticker": "all"}
