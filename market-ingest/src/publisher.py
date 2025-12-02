"""
Kafka producer for market data.
"""
from typing import Dict, Any, List, Optional
import json
import asyncio
from aiokafka import AIOKafkaProducer
import os
import logging

logger = logging.getLogger(__name__)


class MarketDataPublisher:
    """Publishes market data to Kafka topics."""
    
    def __init__(self):
        self.bootstrap_servers = os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092"
        ).split(",")
        self.producer: Optional[AIOKafkaProducer] = None
    
    async def start(self):
        """Start the Kafka producer."""
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
        )
        await self.producer.start()
        logger.info("Kafka producer started")
    
    async def stop(self):
        """Stop the Kafka producer."""
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")
    
    async def publish_tick(self, tick: Dict[str, Any]):
        """Publish a tick to market.ticks topic."""
        if not self.producer:
            await self.start()
        
        try:
            topic = "market.ticks"
            key = f"{tick['symbol']}:{tick['normalized_timestamp'].isoformat()}"
            
            await self.producer.send(topic, value=tick, key=key)
            logger.debug(f"Published tick: {key}")
        except Exception as e:
            logger.error(f"Failed to publish tick: {e}", exc_info=True)
            raise
    
    async def publish_candle(self, candle: Dict[str, Any]):
        """Publish a candle to market.candles topic."""
        if not self.producer:
            await self.start()
        
        try:
            topic = "market.candles"
            key = f"{candle['symbol']}:{candle['timeframe']}:{candle['normalized_timestamp'].isoformat()}"
            
            await self.producer.send(topic, value=candle, key=key)
            logger.debug(f"Published candle: {key}")
        except Exception as e:
            logger.error(f"Failed to publish candle: {e}", exc_info=True)
            raise
    
    async def publish_batch(
        self,
        ticks: List[Dict[str, Any]] = None,
        candles: List[Dict[str, Any]] = None
    ):
        """Publish a batch of ticks and candles."""
        if not self.producer:
            await self.start()
        
        if ticks:
            for tick in ticks:
                await self.publish_tick(tick)
        
        if candles:
            for candle in candles:
                await self.publish_candle(candle)

