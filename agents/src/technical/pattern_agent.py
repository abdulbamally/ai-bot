"""
Pattern Recognition Agent.
"""
from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class PatternRecognitionAgent(BaseTradingAgent):
    """Agent that recognizes candlestick patterns."""
    
    def __init__(self):
        super().__init__(
            agent_id="pattern-agent-v1",
            name="Pattern Recognition Analyst",
            role="Technical Analyst specializing in candlestick patterns",
            goal="Identify bullish and bearish candlestick patterns to predict price reversals",
            backstory="You are an expert in Japanese candlestick analysis, known for identifying reversal patterns."
        )
    
    def detect_patterns(self, df: pd.DataFrame) -> List[Tuple[str, float]]:
        """Detect candlestick patterns."""
        patterns = []
        
        if len(df) < 3:
            return patterns
        
        # Get recent candles
        c0 = df.iloc[-1]  # Current
        c1 = df.iloc[-2] if len(df) > 1 else c0  # Previous
        c2 = df.iloc[-3] if len(df) > 2 else c1  # Two before
        
        body0 = abs(c0["close"] - c0["open"])
        body1 = abs(c1["close"] - c1["open"])
        upper_shadow0 = c0["high"] - max(c0["open"], c0["close"])
        lower_shadow0 = min(c0["open"], c0["close"]) - c0["low"]
        
        # Hammer pattern (bullish reversal)
        if (lower_shadow0 > 2 * body0 and upper_shadow0 < body0 and
            c0["close"] > c0["open"]):
            patterns.append(("HAMMER", 0.6))
        
        # Shooting star (bearish reversal)
        if (upper_shadow0 > 2 * body0 and lower_shadow0 < body0 and
            c0["close"] < c0["open"]):
            patterns.append(("SHOOTING_STAR", 0.6))
        
        # Engulfing patterns
        if (c0["close"] > c0["open"] and c1["close"] < c1["open"] and
            c0["open"] < c1["close"] and c0["close"] > c1["open"]):
            patterns.append(("BULLISH_ENGULFING", 0.7))
        
        if (c0["close"] < c0["open"] and c1["close"] > c1["open"] and
            c0["open"] > c1["close"] and c0["close"] < c1["open"]):
            patterns.append(("BEARISH_ENGULFING", 0.7))
        
        # Doji (indecision)
        if body0 < (c0["high"] - c0["low"]) * 0.1:
            patterns.append(("DOJI", 0.3))
        
        return patterns
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data for patterns."""
        candles = market_data.get("candles", [])
        if len(candles) < 3:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for pattern recognition",
                features={"patterns": []}
            )
        
        df = pd.DataFrame(candles)
        df = df.sort_values("normalized_timestamp")
        
        # Detect patterns
        patterns = self.detect_patterns(df)
        
        if not patterns:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.2,
                explanation="No significant candlestick patterns detected",
                features={"patterns": []}
            )
        
        # Aggregate pattern signals
        bullish_score = sum(conf for name, conf in patterns if "BULLISH" in name or name == "HAMMER")
        bearish_score = sum(conf for name, conf in patterns if "BEARISH" in name or name == "SHOOTING_STAR")
        neutral_score = sum(conf for name, conf in patterns if name == "DOJI")
        
        pattern_names = [name for name, _ in patterns]
        
        if bullish_score > bearish_score and bullish_score > 0.5:
            vote = "BUY"
            confidence = min(0.8, bullish_score)
            explanation = f"Bullish patterns detected: {', '.join(pattern_names)}"
        elif bearish_score > bullish_score and bearish_score > 0.5:
            vote = "SELL"
            confidence = min(0.8, bearish_score)
            explanation = f"Bearish patterns detected: {', '.join(pattern_names)}"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"Mixed or weak patterns: {', '.join(pattern_names)}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "patterns": pattern_names,
                "bullish_score": float(bullish_score),
                "bearish_score": float(bearish_score),
                "neutral_score": float(neutral_score)
            }
        )

