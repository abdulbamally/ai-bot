"""Initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Market ticks
    op.create_table(
        'market_ticks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('bid', sa.Float(), nullable=False),
        sa.Column('ask', sa.Float(), nullable=False),
        sa.Column('volume', sa.BigInteger(), nullable=True),
        sa.Column('provider_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ingest_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('normalized_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_id', sa.String(100), nullable=False),
        sa.Column('metadata', postgresql.JSON, nullable=True),
    )
    op.create_index('idx_ticks_symbol_time', 'market_ticks', ['symbol', 'provider_timestamp'])
    op.create_index('idx_ticks_ingest_time', 'market_ticks', ['ingest_timestamp'])

    # Market candles
    op.create_table(
        'market_candles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('timeframe', sa.String(10), nullable=False),
        sa.Column('open', sa.Float(), nullable=False),
        sa.Column('high', sa.Float(), nullable=False),
        sa.Column('low', sa.Float(), nullable=False),
        sa.Column('close', sa.Float(), nullable=False),
        sa.Column('volume', sa.BigInteger(), nullable=True),
        sa.Column('provider_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ingest_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('normalized_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_id', sa.String(100), nullable=False),
        sa.Column('metadata', postgresql.JSON, nullable=True),
    )
    op.create_index('idx_candles_symbol_timeframe_time', 'market_candles', ['symbol', 'timeframe', 'normalized_timestamp'])

    # Convert market_candles to hypertable
    op.execute("SELECT create_hypertable('market_candles', 'normalized_timestamp');")
    op.execute("SELECT create_hypertable('market_ticks', 'normalized_timestamp');")

    # Agent runs
    op.create_table(
        'agent_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('cycle_id', sa.String(100), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('timeframe', sa.String(10), nullable=False),
        sa.Column('vote', sa.String(20), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('features', postgresql.JSON, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('idx_agent_runs_agent_cycle', 'agent_runs', ['agent_id', 'cycle_id'])
    op.create_index('idx_agent_runs_timestamp', 'agent_runs', ['created_at'])

    # Agent votes
    op.create_table(
        'agent_votes',
        sa.Column('vote_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('timeframe', sa.String(10), nullable=False),
        sa.Column('cycle_id', sa.String(100), nullable=False),
        sa.Column('vote', sa.String(20), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('features', postgresql.JSON, nullable=True),
        sa.Column('provider_timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ingest_timestamp', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('idx_votes_cycle', 'agent_votes', ['cycle_id'])
    op.create_index('idx_votes_agent_cycle', 'agent_votes', ['agent_id', 'cycle_id'])

    # Decision cycles
    op.create_table(
        'decision_cycles',
        sa.Column('cycle_id', sa.String(100), primary_key=True),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('timeframe', sa.String(10), nullable=False),
        sa.Column('decision', sa.String(20), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=True),
        sa.Column('stop_loss', sa.Float(), nullable=True),
        sa.Column('take_profit', sa.Float(), nullable=True),
        sa.Column('rationale', postgresql.JSON, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('idx_cycles_symbol_time', 'decision_cycles', ['symbol', 'created_at'])

    # Trades
    op.create_table(
        'trades',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('request_id', sa.String(100), nullable=False, unique=True),
        sa.Column('user_account_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('decision_id', sa.String(100), nullable=True),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('side', sa.String(10), nullable=False),
        sa.Column('volume', sa.Float(), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=False),
        sa.Column('exit_price', sa.Float(), nullable=True),
        sa.Column('stop_loss', sa.Float(), nullable=True),
        sa.Column('take_profit', sa.Float(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('mt5_ticket', sa.BigInteger(), nullable=True),
        sa.Column('pnl', sa.Float(), nullable=True),
        sa.Column('pnl_pips', sa.Float(), nullable=True),
        sa.Column('slippage_pips', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('filled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', postgresql.JSON, nullable=True),
    )
    op.create_index('idx_trades_user_account', 'trades', ['user_account_id', 'created_at'])
    op.create_index('idx_trades_decision', 'trades', ['decision_id'])

    # Models
    op.create_table(
        'models',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=False),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('s3_path', sa.String(500), nullable=False),
        sa.Column('metrics', postgresql.JSON, nullable=True),
        sa.Column('is_active', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('idx_models_name', 'models', ['model_name'])
    op.create_index('idx_models_active', 'models', ['is_active'])

    # Training runs
    op.create_table(
        'training_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('config', postgresql.JSON, nullable=True),
        sa.Column('metrics', postgresql.JSON, nullable=True),
        sa.Column('s3_data_path', sa.String(500), nullable=True),
        sa.Column('s3_model_path', sa.String(500), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
    )
    op.create_index('idx_training_runs_model', 'training_runs', ['model_name', 'started_at'])

    # News items
    op.create_table(
        'news_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('headline', sa.Text(), nullable=False),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('url', sa.String(500), nullable=True),
        sa.Column('symbol', sa.String(20), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ingested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('metadata', postgresql.JSON, nullable=True),
    )
    op.create_index('idx_news_timestamp', 'news_items', ['published_at'])
    op.create_index('idx_news_symbol', 'news_items', ['symbol'])

    # Sentiment scores
    op.create_table(
        'sentiment_scores',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('news_item_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=True),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('label', sa.String(20), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('idx_sentiment_news', 'sentiment_scores', ['news_item_id'])
    op.create_index('idx_sentiment_timestamp', 'sentiment_scores', ['created_at'])


def downgrade() -> None:
    op.drop_table('sentiment_scores')
    op.drop_table('news_items')
    op.drop_table('training_runs')
    op.drop_table('models')
    op.drop_table('trades')
    op.drop_table('decision_cycles')
    op.drop_table('agent_votes')
    op.drop_table('agent_runs')
    op.drop_table('market_candles')
    op.drop_table('market_ticks')

