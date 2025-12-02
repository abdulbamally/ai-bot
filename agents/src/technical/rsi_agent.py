"""
RSI (Relative Strength Index) Agent.
"""
from typing import Dict, Any
import pandas as pd
import numpy as np
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class RSIAgent(BaseTradingAgent):
    """Agent that analyzes RSI indicator."""
    
    def __init__(self):
        super().__init__(
            agent_id="rsi-agent-v1",
            name="RSI Analyst",
            role="Technical Analyst specializing in RSI (Relative Strength Index)",
            goal="Identify overbought and oversold conditions using RSI to generate trading signals",
            backstory="You are an expert technical analyst with years of experience using RSI to identify market reversals and momentum shifts."
        )
    
    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        # Avoid division by zero
        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        return rsi.fillna(50.0)  # Fill NaN with neutral RSI value
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using RSI."""
        candles = market_data.get("candles", [])
        if len(candles) < 15:
            # Not enough data
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for RSI calculation",
                features={"rsi": None, "period": 14}
            )
        
        # Convert to DataFrame
        df = pd.DataFrame(candles)
        if df.empty or "close" not in df.columns:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Invalid candle data: missing close prices",
                features={"rsi": None, "period": 14}
            )
        
        df = df.sort_values("normalized_timestamp")
        closes = df["close"]
        
        # Calculate RSI
        rsi = self.calculate_rsi(closes, period=14)
        current_rsi = rsi.iloc[-1]
        
        # Determine vote based on RSI
        if pd.isna(current_rsi):
            vote = "NEUTRAL"
            confidence = 0.0
            explanation = "RSI calculation failed"
        elif current_rsi < 30:
            # Oversold - bullish signal
            vote = "BUY"
            confidence = min(0.9, 0.5 + (30 - current_rsi) / 30 * 0.4)
            explanation = f"RSI is oversold at {current_rsi:.2f}, indicating potential upward reversal"
        elif current_rsi > 70:
            # Overbought - bearish signal
            vote = "SELL"
            confidence = min(0.9, 0.5 + (current_rsi - 70) / 30 * 0.4)
            explanation = f"RSI is overbought at {current_rsi:.2f}, indicating potential downward reversal"
        else:
            # Neutral zone
            vote = "NEUTRAL"
            if current_rsi < 40:
                confidence = 0.3
                explanation = f"RSI at {current_rsi:.2f} shows slight oversold condition"
            elif current_rsi > 60:
                confidence = 0.3
                explanation = f"RSI at {current_rsi:.2f} shows slight overbought condition"
            else:
                confidence = 0.1
                explanation = f"RSI at {current_rsi:.2f} is in neutral zone"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "rsi": float(current_rsi) if not pd.isna(current_rsi) else None,
                "period": 14,
                "rsi_history": rsi.tolist()[-10:] if len(rsi) >= 10 else []
            }
        )

