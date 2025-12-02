"""
Main agent orchestrator service.
"""
import asyncio
import logging
import os
import json
from datetime import datetime, timezone
from typing import Dict, Any, List
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from sqlalchemy.ext.asyncio import AsyncSession

# Import agents
from src.technical.rsi_agent import RSIAgent
from src.technical.ema_agent import EMAAgent
from src.technical.macd_agent import MACDAgent
from src.technical.atr_agent import ATRAgent
from src.technical.volume_agent import VolumeAgent
from src.technical.pattern_agent import PatternRecognitionAgent
from src.sentiment.finbert_agent import FinBERTAgent
from src.sentiment.summarizer_agent import DocumentSummarizerAgent
from src.forecast.tft_agent import TFTForecastAgent
from src.forecast.nbeats_agent import NBEATSAgent
from src.decision.meta_decision_agent import MetaDecisionAgent
from src.execution.execution_agent import ExecutionAgent
from src.schemas import AgentVoteMessage, DecisionCycleMessage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Orchestrates all agents and manages decision cycles."""
    
    def __init__(self):
        # Initialize agents
        self.technical_agents = [
            RSIAgent(),
            EMAAgent(),
            MACDAgent(),
            ATRAgent(),
            VolumeAgent(),
            PatternRecognitionAgent()
        ]
        
        self.sentiment_agents = [
            FinBERTAgent(),
            DocumentSummarizerAgent()
        ]
        
        self.forecast_agents = [
            TFTForecastAgent(),
            NBEATSAgent()
        ]
        
        self.meta_decision_agent = MetaDecisionAgent()
        self.execution_agent = ExecutionAgent()
        
        # Kafka setup
        self.bootstrap_servers = os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092"
        ).split(",")
        
        self.consumer: AIOKafkaConsumer = None
        self.producer: AIOKafkaProducer = None
        
        # State
        self.active_cycles: Dict[str, Dict[str, Any]] = {}
        self.running = False
        self._cycle_cleanup_interval = 3600  # Clean up cycles older than 1 hour
    
    async def start(self):
        """Start the orchestrator."""
        # Start Kafka consumer
        self.consumer = AIOKafkaConsumer(
            "market.candles",
            bootstrap_servers=self.bootstrap_servers,
            group_id="agents-group",
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="latest"
        )
        await self.consumer.start()
        
        # Start Kafka producer
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8")
        )
        await self.producer.start()
        
        self.running = True
        logger.info("Agent orchestrator started")
    
    async def stop(self):
        """Stop the orchestrator."""
        self.running = False
        if self.consumer:
            await self.consumer.stop()
        if self.producer:
            await self.producer.stop()
        logger.info("Agent orchestrator stopped")
    
    async def process_candle(self, candle: Dict[str, Any]):
        """Process a candle and trigger agent analysis."""
        symbol = candle.get("symbol", "XAUUSD")
        timeframe = candle.get("timeframe", "1m")
        cycle_id = f"{symbol}:{timeframe}:{datetime.now(timezone.utc).isoformat()}"
        
        # Collect market data for this cycle
        market_data = {
            "cycle_id": cycle_id,
            "symbol": symbol,
            "timeframe": timeframe,
            "candles": [candle],  # In production, fetch historical candles
            "news_items": [],  # Would fetch from news service
            "documents": []
        }
        
        # Run all agents in parallel for better performance
        all_agents = self.technical_agents + self.sentiment_agents + self.forecast_agents
        all_votes = []
        
        # Create tasks for parallel execution
        async def run_agent(agent):
            try:
                vote = await agent.analyze(market_data)
                # Publish vote
                await self.producer.send(
                    "agent.votes",
                    value=vote.dict(),
                    key=f"{agent.agent_id}:{cycle_id}"
                )
                return vote
            except Exception as e:
                logger.error(f"Error in {agent.agent_id}: {e}", exc_info=True)
                return None
        
        # Execute all agents in parallel
        tasks = [run_agent(agent) for agent in all_agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect successful votes
        for result in results:
            if result is not None and not isinstance(result, Exception):
                all_votes.append(result)
        
        # Aggregate votes into decision
        if all_votes:
            decision = self.meta_decision_agent.aggregate_votes(all_votes)
            
            # Publish decision
            await self.producer.send(
                "decision.cycles",
                value=decision.dict(),
                key=cycle_id
            )
            
            logger.info(f"Decision cycle {cycle_id}: {decision.decision} (confidence: {decision.confidence:.2f})")
    
    async def _cleanup_old_cycles(self):
        """Periodically clean up old decision cycles."""
        while self.running:
            await asyncio.sleep(self._cycle_cleanup_interval)
            current_time = datetime.now(timezone.utc)
            # Remove cycles older than cleanup interval
            cutoff_time = current_time.timestamp() - self._cycle_cleanup_interval
            self.active_cycles = {
                k: v for k, v in self.active_cycles.items()
                if v.get("created_at", 0) > cutoff_time
            }
            logger.debug(f"Cleaned up old cycles, {len(self.active_cycles)} remaining")
    
    async def run(self):
        """Main run loop."""
        # Start cleanup task
        cleanup_task = asyncio.create_task(self._cleanup_old_cycles())
        
        try:
            async for message in self.consumer:
                if not self.running:
                    break
                
                candle = message.value
                await self.process_candle(candle)
        
        except Exception as e:
            logger.error(f"Error in run loop: {e}", exc_info=True)
        finally:
            cleanup_task.cancel()
            try:
                await cleanup_task
            except asyncio.CancelledError:
                pass


async def main():
    """Main entry point."""
    orchestrator = AgentOrchestrator()
    
    try:
        await orchestrator.start()
        await orchestrator.run()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        await orchestrator.stop()


if __name__ == "__main__":
    asyncio.run(main())

