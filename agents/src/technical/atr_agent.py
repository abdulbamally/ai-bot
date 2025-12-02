"""
ATR (Average True Range) / Volatility Agent.
"""
from typing import Dict, Any
import pandas as pd
import numpy as np
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class ATRAgent(BaseTradingAgent):
    """Agent that analyzes volatility using ATR."""
    
    def __init__(self):
        super().__init__(
            agent_id="atr-agent-v1",
            name="Volatility Analyst",
            role="Technical Analyst specializing in volatility and risk assessment",
            goal="Assess market volatility using ATR to determine risk-adjusted trading signals",
            backstory="You are an expert in volatility analysis, helping traders understand market risk and position sizing."
        )
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range."""
        high = df["high"]
        low = df["low"]
        close = df["close"]
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        return atr
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using ATR."""
        candles = market_data.get("candles", [])
        if len(candles) < 15:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for ATR calculation",
                features={"atr": None, "volatility_ratio": None}
            )
        
        df = pd.DataFrame(candles)
        df = df.sort_values("normalized_timestamp")
        
        # Calculate ATR
        atr = self.calculate_atr(df, period=14)
        current_atr = atr.iloc[-1]
        avg_atr = atr.iloc[-20:].mean() if len(atr) >= 20 else current_atr
        
        # Calculate price change
        current_price = df["close"].iloc[-1]
        price_change = (df["close"].iloc[-1] - df["close"].iloc[-5]) / df["close"].iloc[-5] if len(df) >= 5 else 0
        
        # Volatility ratio
        volatility_ratio = current_atr / avg_atr if avg_atr > 0 else 1.0
        
        # Determine vote based on volatility and price action
        if volatility_ratio > 1.5:
            # High volatility - be cautious
            vote = "NEUTRAL"
            confidence = 0.2
            explanation = f"High volatility detected (ATR ratio: {volatility_ratio:.2f}). Market conditions too risky for clear signal."
        elif volatility_ratio < 0.7:
            # Low volatility - potential breakout
            if price_change > 0.001:  # 0.1% upward movement
                vote = "BUY"
                confidence = 0.55
                explanation = f"Low volatility with upward price movement. Potential breakout. ATR: {current_atr:.2f}, Ratio: {volatility_ratio:.2f}"
            elif price_change < -0.001:
                vote = "SELL"
                confidence = 0.55
                explanation = f"Low volatility with downward price movement. Potential breakdown. ATR: {current_atr:.2f}, Ratio: {volatility_ratio:.2f}"
            else:
                vote = "NEUTRAL"
                confidence = 0.3
                explanation = f"Low volatility, waiting for direction. ATR: {current_atr:.2f}, Ratio: {volatility_ratio:.2f}"
        else:
            # Normal volatility
            if price_change > 0.002:  # 0.2% upward
                vote = "BUY"
                confidence = 0.5
                explanation = f"Normal volatility with bullish momentum. ATR: {current_atr:.2f}, Price change: {price_change*100:.2f}%"
            elif price_change < -0.002:
                vote = "SELL"
                confidence = 0.5
                explanation = f"Normal volatility with bearish momentum. ATR: {current_atr:.2f}, Price change: {price_change*100:.2f}%"
            else:
                vote = "NEUTRAL"
                confidence = 0.3
                explanation = f"Normal volatility, neutral price action. ATR: {current_atr:.2f}, Ratio: {volatility_ratio:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "atr": float(current_atr),
                "avg_atr": float(avg_atr),
                "volatility_ratio": float(volatility_ratio),
                "price_change_pct": float(price_change * 100)
            }
        )

