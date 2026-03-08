"""
MarketLens SQLAlchemy Entity Models
===================================
Defines the ORM entities for the market_events table.
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, Index, Boolean
)
from sqlalchemy.dialects.postgresql import JSONB
from models.database import Base


class MarketEventEntity(Base):
    """
    Market Event Entity - stores detected anomalies and causal narratives.
    
    Schema: market_events table
    - id: Primary key
    - ticker: Stock ticker symbol (e.g., 'SBIN', 'RELIANCE')
    - timestamp: Event detection timestamp (UTC)
    - price: Current price at detection
    - z_score: Calculated Z-score value
    - summary: Gemini-generated causal narrative
    - spacy_entities: JSON blob of extracted spaCy entities
    - direction: Price movement direction ('UP' or 'DOWN')
    - delta_percent: Percentage change from rolling mean
    - is_active: Whether alert is still active
    """
    
    __tablename__ = "market_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    price = Column(Float, nullable=False)
    z_score = Column(Float, nullable=False)
    summary = Column(Text, nullable=True)
    spacy_entities = Column(JSONB, nullable=True, default=dict)
    direction = Column(String(10), nullable=False, default="UP")
    delta_percent = Column(Float, nullable=False, default=0.0)
    rolling_mean = Column(Float, nullable=True)
    rolling_std = Column(Float, nullable=True)
    source_filing = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Composite indexes for common queries
    __table_args__ = (
        Index('idx_ticker_timestamp', 'ticker', 'timestamp'),
        Index('idx_active_alerts', 'is_active', 'timestamp'),
        Index('idx_zscore_desc', z_score.desc()),
    )
    
    def __repr__(self) -> str:
        return (
            f"<MarketEvent(id={self.id}, ticker={self.ticker}, "
            f"z_score={self.z_score:.2f}, direction={self.direction})>"
        )
    
    def to_dict(self) -> dict:
        """Convert entity to dictionary."""
        return {
            "id": self.id,
            "ticker": self.ticker,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "price": self.price,
            "z_score": round(self.z_score, 4) if self.z_score else None,
            "summary": self.summary,
            "spacy_entities": self.spacy_entities,
            "direction": self.direction,
            "delta_percent": round(self.delta_percent, 2) if self.delta_percent else None,
            "rolling_mean": round(self.rolling_mean, 2) if self.rolling_mean else None,
            "rolling_std": round(self.rolling_std, 4) if self.rolling_std else None,
            "source_filing": self.source_filing,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
