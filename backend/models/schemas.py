"""
MarketLens Pydantic Schemas
===========================
Request/Response schemas for API validation.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class MarketEventBase(BaseModel):
    """Base schema for market events."""
    ticker: str = Field(..., min_length=1, max_length=20, description="Stock ticker symbol")
    price: float = Field(..., gt=0, description="Current market price")
    z_score: float = Field(..., description="Calculated Z-score")
    direction: str = Field(..., pattern="^(UP|DOWN)$", description="Price movement direction")
    delta_percent: float = Field(default=0.0, description="Percentage change from mean")


class MarketEventCreate(MarketEventBase):
    """Schema for creating a new market event."""
    summary: Optional[str] = Field(None, description="Causal narrative summary")
    spacy_entities: Optional[dict] = Field(default_factory=dict, description="Extracted NLP entities")
    rolling_mean: Optional[float] = Field(None, description="30-day rolling mean")
    rolling_std: Optional[float] = Field(None, description="30-day rolling std deviation")
    source_filing: Optional[str] = Field(None, description="Source corporate filing URL")


class MarketEvent(MarketEventBase):
    """Schema for market event response."""
    id: int
    timestamp: datetime
    summary: Optional[str] = None
    spacy_entities: Optional[dict] = None
    rolling_mean: Optional[float] = None
    rolling_std: Optional[float] = None
    source_filing: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    
    class Config:
        from_attributes = True


class AlertPayload(BaseModel):
    """
    WebSocket alert payload schema.
    
    Sent to frontend via /ws/alerts endpoint.
    """
    ticker: str = Field(..., description="Stock ticker symbol")
    z_score: float = Field(..., description="Anomaly Z-score")
    narrative: str = Field(..., description="Gemini-generated causal narrative")
    timestamp: str = Field(..., description="ISO-8601 formatted timestamp")
    price: float = Field(..., description="Current price")
    direction: str = Field(..., description="UP or DOWN")
    delta_percent: float = Field(..., description="Percentage price change")
    spacy_entities: Optional[dict] = Field(default_factory=dict, description="Extracted entities")
    
    class Config:
        json_schema_extra = {
            "example": {
                "ticker": "SBIN",
                "z_score": 3.4,
                "narrative": "State Bank of India experienced a significant price surge...",
                "timestamp": "2026-02-05T10:30:00Z",
                "price": 825.50,
                "direction": "UP",
                "delta_percent": 4.25,
                "spacy_entities": {
                    "ORG": ["State Bank of India", "RBI"],
                    "PERCENT": ["15%"],
                    "MONEY": ["₹50,000 crore"]
                }
            }
        }


class TickerRequest(BaseModel):
    """Request schema for ticker operations."""
    ticker: str = Field(..., min_length=1, max_length=20)


class TickerListRequest(BaseModel):
    """Request schema for multiple tickers."""
    tickers: list[str] = Field(..., min_length=1, max_length=100)


class AnalysisResponse(BaseModel):
    """Response schema for analysis results."""
    ticker: str
    is_anomaly: bool
    z_score: float
    price: float
    rolling_mean: float
    rolling_std: float
    delta_percent: float
    direction: str
    timestamp: str
    narrative: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = "healthy"
    timestamp: str
    version: str = "1.0.0"
    database: str = "connected"
    services: dict = Field(default_factory=dict)
