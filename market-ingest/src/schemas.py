"""
Pydantic schemas for market data messages.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class MarketTickMessage(BaseModel):
    """Market tick message schema."""
    symbol: str = Field(..., description="Trading symbol (e.g., XAUUSD)")
    bid: float = Field(..., description="Bid price")
    ask: float = Field(..., description="Ask price")
    volume: Optional[int] = Field(None, description="Volume")
    provider_timestamp: datetime = Field(..., description="Timestamp from provider")
    ingest_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Ingestion timestamp")
    normalized_timestamp: datetime = Field(..., description="Normalized timestamp")
    source_id: str = Field(..., description="Source identifier")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class MarketCandleMessage(BaseModel):
    """Market candle message schema."""
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Timeframe (1m, 5m, 1h, etc.)")
    open: float = Field(..., description="Open price")
    high: float = Field(..., description="High price")
    low: float = Field(..., description="Low price")
    close: float = Field(..., description="Close price")
    volume: Optional[int] = Field(None, description="Volume")
    provider_timestamp: datetime = Field(..., description="Timestamp from provider")
    ingest_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Ingestion timestamp")
    normalized_timestamp: datetime = Field(..., description="Normalized timestamp")
    source_id: str = Field(..., description="Source identifier")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

