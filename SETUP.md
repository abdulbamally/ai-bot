# Setup Guide

## Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Flutter SDK (for mobile app)
- Kubernetes cluster (for production)
- Kafka cluster (or use docker-compose)
- PostgreSQL with TimescaleDB extension
- S3-compatible storage (MinIO for local dev)

## Quick Start

### 1. Clone and Setup

```bash
cd "AI Trading Bot v2"
cp .env.example .env
# Edit .env with your configuration
```

### 2. Start Infrastructure

```bash
docker-compose -f docker-compose.dev.yml up -d
```

This starts:
- Zookeeper & Kafka
- TimescaleDB
- Redis
- MinIO (S3)
- Prometheus & Grafana

### 3. Run Database Migrations

```bash
cd data-platform
pip install -r requirements.txt
alembic upgrade head
```

### 4. Start Services

#### Market Ingest
```bash
cd market-ingest
pip install -r requirements.txt
python -m src.main
```

#### Agents Service
```bash
cd agents
pip install -r requirements.txt
python -m src.main
```

#### API Gateway
```bash
cd api-gateway
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8000
```

#### Auth Service
```bash
cd auth
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8001
```

#### MT5 Bridge
```bash
cd mt5-bridge
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8006
```

#### Model Server
```bash
cd model-server
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8007
```

### 5. Run Flutter App

```bash
cd mobile-app
flutter pub get
flutter run
```

## Production Deployment

### Using Kubernetes

1. Build and push Docker images:
```bash
docker build -t your-registry/api-gateway:latest ./api-gateway
docker push your-registry/api-gateway:latest
# Repeat for all services
```

2. Deploy using Helm:
```bash
helm install trading-bot ./helm/trading-bot
```

3. Apply Kubernetes manifests:
```bash
kubectl apply -f k8s/
```

## Configuration

### Environment Variables

Key environment variables to configure:

- `DATABASE_URL`: PostgreSQL connection string
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka broker addresses
- `JWT_SECRET_KEY`: Secret for JWT tokens
- `METAAPI_API_KEY`: MetaApi API key
- `MT5_SERVER`, `MT5_LOGIN`, `MT5_PASSWORD`: MT5 credentials
- `OPENAI_API_KEY`: For LLM summarization
- `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`: S3 configuration

### MT5 Setup

1. Get MetaApi account and API key
2. Link your MT5 account to MetaApi
3. Set `METAAPI_API_KEY` and `METAAPI_ACCOUNT_ID` in environment

### Model Training

The training pipeline runs weekly. To trigger manually:

```bash
cd training-pipeline
python -m src.train
```

## Testing

### Unit Tests

```bash
# For each service
cd <service-directory>
pytest tests/
```

### Integration Tests

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up -d

# Run integration tests
pytest tests/integration/
```

## Monitoring

### Prometheus

Access at: http://localhost:9090

### Grafana

Access at: http://localhost:3000
- Default credentials: admin/admin
- Import dashboard from `monitoring/grafana/dashboards/`

## Troubleshooting

### Kafka Connection Issues

```bash
# Check Kafka is running
docker ps | grep kafka

# Check Kafka logs
docker logs <kafka-container-id>
```

### Database Connection Issues

```bash
# Check TimescaleDB
docker ps | grep timescale

# Test connection
psql -h localhost -U trading_user -d trading_db
```

### Agent Not Producing Votes

- Check Kafka topics: `kafka-console-consumer --bootstrap-server localhost:9092 --topic agent.votes`
- Check agent logs for errors
- Verify market data is being ingested

## Next Steps

1. Configure real market data source (replace mock data)
2. Train initial ML models
3. Set up production secrets management (Vault/KMS)
4. Configure monitoring alerts
5. Set up CI/CD pipeline
6. Deploy to production Kubernetes cluster

## Support

For issues or questions, refer to:
- `ARCHITECTURE.md` for system design
- `README.md` for overview
- Service-specific README files in each directory

