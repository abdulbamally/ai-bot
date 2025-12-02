"""
Market data ingestion service main entry point.
"""
import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Optional
import aiohttp
from src.normalizer import normalize_tick
from src.candle_aggregator import CandleAggregator
from src.publisher import MarketDataPublisher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class MarketDataIngester:
    """Main market data ingestion service."""
    
    def __init__(self):
        self.symbol = os.getenv("TRADING_SYMBOL", "XAUUSD")
        self.source_id = os.getenv("SOURCE_ID", "market-ingest-v1")
        self.aggregator = CandleAggregator(timeframes=["1m", "5m", "1h"])
        self.publisher = MarketDataPublisher()
        self.running = False
    
    async def start(self):
        """Start the ingestion service."""
        await self.publisher.start()
        self.running = True
        logger.info(f"Market data ingester started for {self.symbol}")
    
    async def stop(self):
        """Stop the ingestion service."""
        self.running = False
        await self.publisher.stop()
        logger.info("Market data ingester stopped")
    
    async def ingest_from_mock(self):
        """Mock data source for development/testing."""
        base_price = 2320.0
        price_variance = 5.0
        
        while self.running:
            try:
                # Generate mock tick
                import random
                price_change = random.uniform(-price_variance, price_variance)
                current_price = base_price + price_change
                base_price = current_price  # Random walk
                
                tick_data = {
                    "bid": current_price - 0.1,
                    "ask": current_price + 0.1,
                    "timestamp": datetime.now(timezone.utc),
                    "volume": random.randint(100, 1000)
                }
                
                # Normalize and publish tick
                normalized_tick = normalize_tick(tick_data, self.source_id, self.symbol)
                await self.publisher.publish_tick(normalized_tick)
                
                # Aggregate into candles
                completed_candles = self.aggregator.add_tick(normalized_tick)
                for candle in completed_candles:
                    await self.publisher.publish_candle(candle)
                
                # Wait before next tick
                await asyncio.sleep(1)  # 1 tick per second for demo
                
            except Exception as e:
                logger.error(f"Error in mock ingestion: {e}", exc_info=True)
                await asyncio.sleep(5)
    
    async def ingest_from_websocket(self, ws_url: str):
        """Ingest from WebSocket source."""
        async with aiohttp.ClientSession() as session:
            while self.running:
                try:
                    async with session.ws_connect(ws_url) as ws:
                        logger.info(f"Connected to WebSocket: {ws_url}")
                        
                        async for msg in ws:
                            if msg.type == aiohttp.WSMsgType.TEXT:
                                data = msg.json()
                                
                                # Normalize tick
                                normalized_tick = normalize_tick(
                                    data,
                                    self.source_id,
                                    self.symbol
                                )
                                
                                # Publish tick
                                await self.publisher.publish_tick(normalized_tick)
                                
                                # Aggregate into candles
                                completed_candles = self.aggregator.add_tick(normalized_tick)
                                for candle in completed_candles:
                                    await self.publisher.publish_candle(candle)
                            
                            elif msg.type == aiohttp.WSMsgType.ERROR:
                                logger.error(f"WebSocket error: {ws.exception()}")
                                break
                
                except Exception as e:
                    logger.error(f"WebSocket connection error: {e}", exc_info=True)
                    await asyncio.sleep(5)  # Retry after 5s


async def main():
    """Main entry point."""
    ingester = MarketDataIngester()
    
    try:
        await ingester.start()
        
        # Use mock data source for development
        # In production, replace with actual WebSocket URL
        ws_url = os.getenv("MARKET_DATA_WS_URL")
        
        if ws_url:
            await ingester.ingest_from_websocket(ws_url)
        else:
            logger.info("Using mock data source (set MARKET_DATA_WS_URL for real data)")
            await ingester.ingest_from_mock()
    
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        await ingester.stop()


if __name__ == "__main__":
    asyncio.run(main())

