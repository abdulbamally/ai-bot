"""
Message schemas for agent communication.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class AgentVoteMessage(BaseModel):
    """Agent vote message schema."""
    vote_id: str = Field(..., description="Unique vote ID")
    agent_id: str = Field(..., description="Agent identifier")
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Timeframe (1m, 5m, 1h)")
    cycle_id: str = Field(..., description="Decision cycle ID")
    vote: str = Field(..., description="Vote: BUY, SELL, or NEUTRAL")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0-1")
    explanation: Optional[str] = Field(None, description="Human-readable explanation")
    features: Dict[str, Any] = Field(default_factory=dict, description="Agent-specific features")
    provider_timestamp: datetime = Field(..., description="Provider timestamp")
    ingest_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Ingestion timestamp")


class DecisionCycleMessage(BaseModel):
    """Decision cycle message schema."""
    cycle_id: str = Field(..., description="Unique cycle ID")
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Timeframe")
    decision: str = Field(..., description="Decision: BUY, SELL, or NONE")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Aggregated confidence")
    entry_price: Optional[float] = Field(None, description="Suggested entry price")
    sl: Optional[float] = Field(None, description="Stop loss")
    tp: Optional[float] = Field(None, description="Take profit")
    rationale: List[Dict[str, Any]] = Field(default_factory=list, description="Agent votes rationale")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")


class ExecutionRequestMessage(BaseModel):
    """Execution request message schema."""
    request_id: str = Field(..., description="Unique request ID")
    user_account_id: str = Field(..., description="User account ID")
    decision_id: str = Field(..., description="Decision cycle ID")
    symbol: str = Field(..., description="Trading symbol")
    side: str = Field(..., description="BUY or SELL")
    volume: float = Field(..., gt=0, description="Trade volume")
    type: str = Field(default="market", description="Order type: market or limit")
    sl: Optional[float] = Field(None, description="Stop loss")
    tp: Optional[float] = Field(None, description="Take profit")
    max_slippage_pips: int = Field(default=5, description="Max slippage in pips")
    trace_id: str = Field(..., description="Trace ID for logging")

