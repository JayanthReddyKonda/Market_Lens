"""
MarketLens Analysis Router
==========================
REST endpoints for on-demand analysis and historical queries.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from models.database import get_db
from models.entities import MarketEventEntity
from models.schemas import (
    MarketEvent, TickerRequest, AnalysisResponse, MarketEventCreate
)
from logic.anomaly_detector import AnomalyDetector
from services.market_data import MarketDataService
from services.nlp_pipeline import HybridNLPPipeline
from services.nse_scraper import get_filing_text_for_ticker

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

# Service instances
anomaly_detector = AnomalyDetector()
market_data_service = MarketDataService()
nlp_pipeline = HybridNLPPipeline()


@router.post("/ticker", response_model=AnalysisResponse)
async def analyze_ticker(
    request: TickerRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Analyze a single ticker for anomalies.
    
    - Fetches latest market data
    - Calculates Z-score
    - Generates narrative if anomaly detected
    """
    ticker = market_data_service.normalize_ticker(request.ticker)
    
    # Fetch market data
    df = await market_data_service.fetch_ticker(ticker)
    if df is None or df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No market data available for {ticker}"
        )
    
    # Run anomaly detection
    prices = market_data_service.get_close_prices(df)
    result = anomaly_detector.detect(ticker, prices)
    
    if result is None:
        raise HTTPException(
            status_code=422,
            detail=f"Insufficient data for anomaly detection on {ticker}"
        )
    
    # Generate narrative if anomaly detected
    narrative = None
    filing_text = ""
    if result.is_anomaly:
        # Fetch latest NSE filings for context
        filing_text = await get_filing_text_for_ticker(ticker, days=7)
        
        entities, narrative = await nlp_pipeline.process(
            ticker=ticker,
            z_score=result.z_score,
            price=result.current_price,
            direction=result.direction,
            delta_percent=result.delta_percent,
            filing_text=filing_text  # Now populated by NSE scraper
        )
        
        # Store in database
        event = MarketEventEntity(
            ticker=ticker,
            price=result.current_price,
            z_score=result.z_score,
            summary=narrative,
            spacy_entities=entities.to_dict(),
            direction=result.direction,
            delta_percent=result.delta_percent,
            rolling_mean=result.rolling_mean,
            rolling_std=result.rolling_std,
            source_filing=filing_text[:2000] if filing_text else None,
            is_active=True
        )
        db.add(event)
        await db.commit()
    
    return AnalysisResponse(
        ticker=ticker,
        is_anomaly=result.is_anomaly,
        z_score=result.z_score,
        price=result.current_price,
        rolling_mean=result.rolling_mean,
        rolling_std=result.rolling_std,
        delta_percent=result.delta_percent,
        direction=result.direction,
        timestamp=result.timestamp.isoformat(),
        narrative=narrative
    )


@router.get("/history/{ticker}", response_model=list[MarketEvent])
async def get_ticker_history(
    ticker: str,
    limit: int = Query(default=50, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """
    Get historical anomaly events for a ticker.
    
    Args:
        ticker: Stock ticker symbol
        limit: Maximum number of records to return
    """
    normalized = market_data_service.normalize_ticker(ticker)
    
    query = (
        select(MarketEventEntity)
        .where(MarketEventEntity.ticker == normalized)
        .order_by(desc(MarketEventEntity.timestamp))
        .limit(limit)
    )
    
    result = await db.execute(query)
    events = result.scalars().all()
    
    return events


@router.get("/recent", response_model=list[MarketEvent])
async def get_recent_anomalies(
    limit: int = Query(default=20, ge=1, le=100),
    active_only: bool = Query(default=True),
    db: AsyncSession = Depends(get_db)
):
    """
    Get most recent anomaly events across all tickers.
    
    Args:
        limit: Maximum number of records
        active_only: Filter to active alerts only
    """
    query = select(MarketEventEntity).order_by(
        desc(MarketEventEntity.timestamp)
    )
    
    if active_only:
        query = query.where(MarketEventEntity.is_active == True)
    
    query = query.limit(limit)
    
    result = await db.execute(query)
    events = result.scalars().all()
    
    return events


@router.get("/stats")
async def get_analysis_stats(db: AsyncSession = Depends(get_db)):
    """Get aggregate statistics for detected anomalies."""
    from sqlalchemy import func
    
    # Total events
    total_query = select(func.count(MarketEventEntity.id))
    total_result = await db.execute(total_query)
    total_count = total_result.scalar() or 0
    
    # Active events
    active_query = select(func.count(MarketEventEntity.id)).where(
        MarketEventEntity.is_active == True
    )
    active_result = await db.execute(active_query)
    active_count = active_result.scalar() or 0
    
    # Average Z-score
    avg_z_query = select(func.avg(MarketEventEntity.z_score))
    avg_z_result = await db.execute(avg_z_query)
    avg_z_score = avg_z_result.scalar() or 0
    
    # Count by direction
    up_query = select(func.count(MarketEventEntity.id)).where(
        MarketEventEntity.direction == "UP"
    )
    up_result = await db.execute(up_query)
    up_count = up_result.scalar() or 0
    
    return {
        "total_events": total_count,
        "active_alerts": active_count,
        "avg_z_score": round(avg_z_score, 4) if avg_z_score else 0,
        "up_movements": up_count,
        "down_movements": total_count - up_count,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/deactivate/{event_id}")
async def deactivate_alert(
    event_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Mark an alert as inactive/resolved."""
    # First check if event exists
    query = select(MarketEventEntity.id).where(MarketEventEntity.id == event_id)
    result = await db.execute(query)
    
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Update the event
    from sqlalchemy import update
    stmt = (
        update(MarketEventEntity)
        .where(MarketEventEntity.id == event_id)
        .values(is_active=False, updated_at=datetime.utcnow())
    )
    await db.execute(stmt)
    await db.commit()
    
    return {"status": "deactivated", "event_id": event_id}
