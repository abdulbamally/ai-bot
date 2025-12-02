"""
Volume / Spike Detector Agent.
"""
from typing import Dict, Any
import pandas as pd
import numpy as np
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class VolumeAgent(BaseTradingAgent):
    """Agent that analyzes volume patterns and spikes."""
    
    def __init__(self):
        super().__init__(
            agent_id="volume-agent-v1",
            name="Volume Analyst",
            role="Technical Analyst specializing in volume analysis",
            goal="Identify volume spikes and unusual trading activity to confirm price movements",
            backstory="You are an expert in volume analysis, known for identifying accumulation and distribution patterns."
        )
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using volume patterns."""
        candles = market_data.get("candles", [])
        if len(candles) < 20:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for volume analysis",
                features={"volume_ratio": None, "volume_spike": False}
            )
        
        df = pd.DataFrame(candles)
        df = df.sort_values("normalized_timestamp")
        
        # Filter out candles without volume
        df_with_volume = df[df["volume"].notna()]
        if len(df_with_volume) < 10:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="No volume data available",
                features={"volume_ratio": None, "volume_spike": False}
            )
        
        current_volume = df_with_volume["volume"].iloc[-1]
        avg_volume = df_with_volume["volume"].iloc[-20:].mean() if len(df_with_volume) >= 20 else df_with_volume["volume"].mean()
        
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
        
        # Price change
        current_price = df["close"].iloc[-1]
        prev_price = df["close"].iloc[-2] if len(df) > 1 else current_price
        price_change = (current_price - prev_price) / prev_price if prev_price > 0 else 0
        
        # Determine vote
        volume_spike = volume_ratio > 2.0
        high_volume = volume_ratio > 1.5
        
        if volume_spike and price_change > 0:
            # Volume spike with price increase - bullish
            vote = "BUY"
            confidence = 0.7
            explanation = f"Volume spike detected ({volume_ratio:.2f}x average) with price increase. Strong buying pressure."
        elif volume_spike and price_change < 0:
            # Volume spike with price decrease - bearish
            vote = "SELL"
            confidence = 0.7
            explanation = f"Volume spike detected ({volume_ratio:.2f}x average) with price decrease. Strong selling pressure."
        elif high_volume and price_change > 0.001:
            vote = "BUY"
            confidence = 0.55
            explanation = f"Above-average volume ({volume_ratio:.2f}x) with upward price movement."
        elif high_volume and price_change < -0.001:
            vote = "SELL"
            confidence = 0.55
            explanation = f"Above-average volume ({volume_ratio:.2f}x) with downward price movement."
        elif volume_ratio < 0.5:
            # Low volume - weak signal
            vote = "NEUTRAL"
            confidence = 0.2
            explanation = f"Low volume ({volume_ratio:.2f}x average). Market lacks conviction."
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"Normal volume conditions. Volume ratio: {volume_ratio:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "volume_ratio": float(volume_ratio),
                "volume_spike": volume_spike,
                "current_volume": float(current_volume) if current_volume else None,
                "avg_volume": float(avg_volume) if avg_volume else None,
                "price_change_pct": float(price_change * 100)
            }
        )

