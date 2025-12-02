# Architecture Documentation

## System Overview

The AI Trading Bot v2 is a production-grade, microservices-based trading system for XAUUSD with multi-agent orchestration, ML forecasting, and automated execution.

## Architecture Components

### Microservices

1. **API Gateway** (FastAPI)
   - Single entry point for all client requests
   - Routes to appropriate services
   - Handles authentication/authorization

2. **Auth Service** (FastAPI)
   - User registration and login
   - JWT token generation and validation
   - OAuth2 support

3. **Market Ingest Service**
   - Ingests market data from providers
   - Normalizes ticks and timestamps
   - Aggregates candles with watermark-based late-tick handling
   - Publishes to Kafka topics

4. **Agents Service** (CrewAI)
   - Orchestrates all trading agents
   - Manages decision cycles
   - Publishes agent votes and decisions

5. **MT5 Bridge Service**
   - Integrates with MetaApi and MT5 Python API
   - Executes trades with slippage control
   - Handles retry logic and reconciliation

6. **Model Server**
   - Serves ML models (TFT, N-BEATS, FinBERT)
   - Provides inference endpoints
   - Model versioning and registry

7. **Training Pipeline**
   - Weekly offline training
   - Model evaluation and deployment
   - S3 model storage

### CrewAI Agents

#### Technical Analysis Crew
- **RSI Agent**: Relative Strength Index analysis
- **EMA Agent**: Exponential Moving Average crossovers
- **MACD Agent**: Moving Average Convergence Divergence
- **ATR Agent**: Average True Range / Volatility
- **Volume Agent**: Volume spike detection
- **Pattern Agent**: Candlestick pattern recognition

#### Sentiment Crew
- **FinBERT Agent**: Financial sentiment analysis
- **Document Summarizer Agent**: RAG-based document summarization
- **Social Sentiment Agent**: Social media sentiment aggregation

#### Forecast Crew
- **TFT Agent**: Temporal Fusion Transformer forecasting
- **N-BEATS Agent**: Neural Basis Expansion Analysis forecasting

#### Decision Crew
- **Meta-Decision Agent**: Aggregates all agent votes
- **Trade Validation Agent**: Risk and margin checks
- **Risk Agent**: Position sizing and exposure limits

#### Execution Crew
- **Execution Agent**: Trade execution with retry logic
- **MT5 Bridge Tool**: MT5 integration wrapper

#### Learning Crew
- **Data Collector Agent**: Collects training data
- **Offline Trainer Agent**: Weekly model training
- **Model Deployment Agent**: Model versioning and deployment

## Data Flow

1. **Market Data Ingestion**
   - Market data → Market Ingest Service → Kafka (market.ticks, market.candles)

2. **Agent Processing**
   - Kafka candles → Agents Service → Agent analysis → Kafka (agent.votes)

3. **Decision Making**
   - Agent votes → Meta-Decision Agent → Decision cycle → Kafka (decision.cycles)

4. **Trade Execution**
   - Decision cycle → Execution Agent → MT5 Bridge → Trade execution

5. **Data Storage**
   - All events → TimescaleDB (time-series data)
   - Relational data → PostgreSQL

## Technology Stack

- **Backend**: Python 3.11, FastAPI, asyncio
- **Messaging**: Kafka
- **Database**: TimescaleDB (PostgreSQL extension)
- **ML**: PyTorch, Transformers, FinBERT, TFT, N-BEATS
- **Trading**: MetaApi, MT5 Python API
- **Mobile**: Flutter (Dart)
- **Infrastructure**: Docker, Kubernetes, Helm
- **Monitoring**: Prometheus, Grafana

## Deployment

### Local Development
```bash
docker-compose -f docker-compose.dev.yml up -d
```

### Production (Kubernetes)
```bash
helm install trading-bot ./helm/trading-bot
```

## Security

- JWT-based authentication
- Encrypted MT5 credentials
- Role-based access control
- Secrets management via environment variables
- No plaintext logs

## Monitoring

- Prometheus metrics collection
- Grafana dashboards
- Agent performance tracking
- Trade execution monitoring
- Kafka lag monitoring

