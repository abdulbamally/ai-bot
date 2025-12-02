# AI Trading Bot v2 - XAUUSD Trading System

Production-grade AI-powered XAUUSD trading system with multi-agent orchestration, ML forecasting, and automated execution.

## Architecture

- **Microservices**: FastAPI-based services with async Kafka messaging
- **Multi-Agent System**: CrewAI orchestration with specialized agent crews
- **ML Models**: FinBERT (sentiment), TFT & N-BEATS (forecasting)
- **Data Storage**: TimescaleDB for time-series data, PostgreSQL for relational
- **Messaging**: Kafka for event streaming
- **Execution**: MetaApi + MT5 Python API
- **Mobile**: Flutter app for iOS/Android
- **Deployment**: Docker + Kubernetes

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Flutter SDK (for mobile app)
- Kubernetes cluster (for production)

### Local Development

1. Start infrastructure:
```bash
docker-compose -f docker-compose.dev.yml up -d
```

2. Run database migrations:
```bash
cd data-platform
alembic upgrade head
```

3. Start services (in separate terminals):
```bash
# API Gateway
cd api-gateway && uvicorn main:app --reload

# Market Ingest
cd market-ingest && python -m src.main

# Agents
cd agents && python -m src.main

# Model Server
cd model-server && python -m src.main
```

4. Run Flutter app:
```bash
cd mobile-app
flutter pub get
flutter run
```

## Project Structure

```
.
├── api-gateway/          # FastAPI gateway service
├── auth/                 # Authentication service
├── market-ingest/        # Market data ingestion
├── agents/               # CrewAI multi-agent system
├── meta-decision/        # Decision aggregation service
├── execution-agent/      # Trade execution service
├── mt5-bridge/           # MetaApi/MT5 integration
├── data-platform/        # ETL + TimescaleDB writers
├── model-server/         # ML inference service
├── training-pipeline/    # Weekly offline training
├── mobile-app/           # Flutter mobile application
├── k8s/                  # Kubernetes manifests
├── helm/                 # Helm charts
├── terraform/            # Infrastructure as code
└── ci/                   # CI/CD pipelines
```

## Services

### CrewAI Agents

- **Perception Crew**: Market data ingestion and normalization
- **Sentiment Crew**: News sentiment analysis (FinBERT) and document summarization
- **Technical Analysis Crew**: RSI, EMA, MACD, ATR, Volume, Pattern recognition
- **Forecast Crew**: TFT and N-BEATS forecasting agents
- **Decision Crew**: Meta-decision aggregation with risk validation
- **Execution Crew**: Trade execution with slippage control
- **Learning Crew**: Data collection and offline model training

## License

Proprietary - Internal Use Only

