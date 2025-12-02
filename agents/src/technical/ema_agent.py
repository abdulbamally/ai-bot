"""
EMA (Exponential Moving Average) Agent.
"""
from typing import Dict, Any
import pandas as pd
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class EMAAgent(BaseTradingAgent):
    """Agent that analyzes EMA crossovers."""
    
    def __init__(self):
        super().__init__(
            agent_id="ema-agent-v1",
            name="EMA Analyst",
            role="Technical Analyst specializing in Exponential Moving Averages",
            goal="Identify trend direction and momentum using EMA crossovers",
            backstory="You are an expert in moving average analysis, specializing in identifying golden and death crosses."
        )
    
    def calculate_ema(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculate EMA."""
        return prices.ewm(span=period, adjust=False).mean()
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using EMA crossovers."""
        candles = market_data.get("candles", [])
        if len(candles) < 50:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for EMA calculation",
                features={"ema_fast": None, "ema_slow": None}
            )
        
        df = pd.DataFrame(candles)
        df = df.sort_values("normalized_timestamp")
        closes = df["close"]
        
        # Calculate EMAs
        ema_fast = self.calculate_ema(closes, period=12)
        ema_slow = self.calculate_ema(closes, period=26)
        
        current_price = closes.iloc[-1]
        current_ema_fast = ema_fast.iloc[-1]
        current_ema_slow = ema_slow.iloc[-1]
        prev_ema_fast = ema_fast.iloc[-2] if len(ema_fast) > 1 else current_ema_fast
        prev_ema_slow = ema_slow.iloc[-2] if len(ema_slow) > 1 else current_ema_slow
        
        # Check for crossover
        golden_cross = prev_ema_fast <= prev_ema_slow and current_ema_fast > current_ema_slow
        death_cross = prev_ema_fast >= prev_ema_slow and current_ema_fast < current_ema_slow
        
        # Determine vote
        if golden_cross:
            vote = "BUY"
            confidence = 0.75
            explanation = f"Golden cross detected: EMA(12) crossed above EMA(26). Current price: {current_price:.2f}"
        elif death_cross:
            vote = "SELL"
            confidence = 0.75
            explanation = f"Death cross detected: EMA(12) crossed below EMA(26). Current price: {current_price:.2f}"
        elif current_ema_fast > current_ema_slow and current_price > current_ema_fast:
            # Uptrend
            vote = "BUY"
            confidence = 0.6
            explanation = f"Uptrend: Price above EMA(12) above EMA(26). Price: {current_price:.2f}, EMA12: {current_ema_fast:.2f}, EMA26: {current_ema_slow:.2f}"
        elif current_ema_fast < current_ema_slow and current_price < current_ema_fast:
            # Downtrend
            vote = "SELL"
            confidence = 0.6
            explanation = f"Downtrend: Price below EMA(12) below EMA(26). Price: {current_price:.2f}, EMA12: {current_ema_fast:.2f}, EMA26: {current_ema_slow:.2f}"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"Mixed signals. Price: {current_price:.2f}, EMA12: {current_ema_fast:.2f}, EMA26: {current_ema_slow:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "ema_fast": float(current_ema_fast),
                "ema_slow": float(current_ema_slow),
                "price": float(current_price),
                "golden_cross": golden_cross,
                "death_cross": death_cross
            }
        )

