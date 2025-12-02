# Market Ingest Service

Market data ingestion service that normalizes ticks, aggregates candles, and publishes to Kafka.

## Features

- Tick normalization with timezone handling
- Candle aggregation (1m, 5m, 1h) with watermark-based late-tick handling
- Kafka publishing (market.ticks, market.candles topics)
- WebSocket and mock data source support

## Running

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export TRADING_SYMBOL=XAUUSD

# Run service
python -m src.main
```

### Docker

```bash
docker build -t market-ingest .
docker run --env-file .env market-ingest
```

## Topics

- `market.ticks`: Raw normalized tick data
- `market.candles`: Aggregated candle data

## Environment Variables

- `KAFKA_BOOTSTRAP_SERVERS`: Kafka broker addresses (comma-separated)
- `TRADING_SYMBOL`: Trading symbol (default: XAUUSD)
- `SOURCE_ID`: Source identifier (default: market-ingest-v1)
- `MARKET_DATA_WS_URL`: WebSocket URL for real-time data (optional, uses mock if not set)

