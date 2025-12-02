"""
Database models for TimescaleDB using SQLAlchemy.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, JSON, 
    ForeignKey, Text, Index, BigInteger
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
import uuid

Base = declarative_base()


class MarketTick(Base):
    """Raw market tick data."""
    __tablename__ = "market_ticks"
    __table_args__ = (
        Index('idx_ticks_symbol_time', 'symbol', 'provider_timestamp'),
        Index('idx_ticks_ingest_time', 'ingest_timestamp'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(20), nullable=False, index=True)
    bid = Column(Float, nullable=False)
    ask = Column(Float, nullable=False)
    volume = Column(BigInteger, nullable=True)
    provider_timestamp = Column(DateTime(timezone=True), nullable=False)
    ingest_timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    normalized_timestamp = Column(DateTime(timezone=True), nullable=False)
    source_id = Column(String(100), nullable=False)
    metadata = Column(JSON, nullable=True)


class MarketCandle(Base):
    """Aggregated candle data (1m, 5m, 1h, etc.)."""
    __tablename__ = "market_candles"
    __table_args__ = (
        Index('idx_candles_symbol_timeframe_time', 'symbol', 'timeframe', 'normalized_timestamp'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(20), nullable=False, index=True)
    timeframe = Column(String(10), nullable=False)  # 1m, 5m, 1h, 1d
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(BigInteger, nullable=True)
    provider_timestamp = Column(DateTime(timezone=True), nullable=False)
    ingest_timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    normalized_timestamp = Column(DateTime(timezone=True), nullable=False)
    source_id = Column(String(100), nullable=False)
    metadata = Column(JSON, nullable=True)


class AgentRun(Base):
    """Agent execution records."""
    __tablename__ = "agent_runs"
    __table_args__ = (
        Index('idx_agent_runs_agent_cycle', 'agent_id', 'cycle_id'),
        Index('idx_agent_runs_timestamp', 'created_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(100), nullable=False, index=True)
    cycle_id = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    timeframe = Column(String(10), nullable=False)
    vote = Column(String(20), nullable=False)  # BUY, SELL, NEUTRAL
    confidence = Column(Float, nullable=False)
    explanation = Column(Text, nullable=True)
    features = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class AgentVote(Base):
    """Agent vote messages (denormalized for querying)."""
    __tablename__ = "agent_votes"
    __table_args__ = (
        Index('idx_votes_cycle', 'cycle_id'),
        Index('idx_votes_agent_cycle', 'agent_id', 'cycle_id'),
    )

    vote_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    timeframe = Column(String(10), nullable=False)
    cycle_id = Column(String(100), nullable=False, index=True)
    vote = Column(String(20), nullable=False)
    confidence = Column(Float, nullable=False)
    explanation = Column(Text, nullable=True)
    features = Column(JSON, nullable=True)
    provider_timestamp = Column(DateTime(timezone=True), nullable=False)
    ingest_timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class DecisionCycle(Base):
    """Meta-decision cycles aggregating agent votes."""
    __tablename__ = "decision_cycles"
    __table_args__ = (
        Index('idx_cycles_symbol_time', 'symbol', 'created_at'),
    )

    cycle_id = Column(String(100), primary_key=True)
    symbol = Column(String(20), nullable=False, index=True)
    timeframe = Column(String(10), nullable=False)
    decision = Column(String(20), nullable=False)  # BUY, SELL, NONE
    confidence = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)
    rationale = Column(JSON, nullable=True)  # List of agent votes
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class Trade(Base):
    """Executed trades."""
    __tablename__ = "trades"
    __table_args__ = (
        Index('idx_trades_user_account', 'user_account_id', 'created_at'),
        Index('idx_trades_decision', 'decision_id'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(String(100), nullable=False, unique=True, index=True)
    user_account_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    decision_id = Column(String(100), nullable=True, index=True)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # BUY, SELL
    volume = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)
    status = Column(String(20), nullable=False)  # PENDING, FILLED, PARTIAL, CANCELLED, CLOSED
    mt5_ticket = Column(BigInteger, nullable=True)
    pnl = Column(Float, nullable=True)
    pnl_pips = Column(Float, nullable=True)
    slippage_pips = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    filled_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    metadata = Column(JSON, nullable=True)


class Model(Base):
    """ML model registry."""
    __tablename__ = "models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)  # TFT, NBEATS, FinBERT, etc.
    version = Column(String(50), nullable=False)
    s3_path = Column(String(500), nullable=False)
    metrics = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class TrainingRun(Base):
    """Training run records."""
    __tablename__ = "training_runs"
    __table_args__ = (
        Index('idx_training_runs_model', 'model_name', 'created_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)  # RUNNING, COMPLETED, FAILED
    config = Column(JSON, nullable=True)
    metrics = Column(JSON, nullable=True)
    s3_data_path = Column(String(500), nullable=True)
    s3_model_path = Column(String(500), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)


class NewsItem(Base):
    """News articles and headlines."""
    __tablename__ = "news_items"
    __table_args__ = (
        Index('idx_news_timestamp', 'published_at'),
        Index('idx_news_symbol', 'symbol'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(String(100), nullable=False)
    headline = Column(Text, nullable=False)
    content = Column(Text, nullable=True)
    url = Column(String(500), nullable=True)
    symbol = Column(String(20), nullable=True, index=True)
    published_at = Column(DateTime(timezone=True), nullable=False)
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class SentimentScore(Base):
    """Sentiment analysis scores."""
    __tablename__ = "sentiment_scores"
    __table_args__ = (
        Index('idx_sentiment_news', 'news_item_id'),
        Index('idx_sentiment_timestamp', 'created_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    news_item_id = Column(UUID(as_uuid=True), ForeignKey('news_items.id'), nullable=True)
    agent_id = Column(String(100), nullable=False)  # finbert-agent, social-sentiment-agent
    symbol = Column(String(20), nullable=True)
    score = Column(Float, nullable=False)  # -1 to 1
    label = Column(String(20), nullable=False)  # POSITIVE, NEGATIVE, NEUTRAL
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

