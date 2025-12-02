"""
MACD (Moving Average Convergence Divergence) Agent.
"""
from typing import Dict, Any
import pandas as pd
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class MACDAgent(BaseTradingAgent):
    """Agent that analyzes MACD indicator."""
    
    def __init__(self):
        super().__init__(
            agent_id="macd-agent-v1",
            name="MACD Analyst",
            role="Technical Analyst specializing in MACD",
            goal="Identify momentum and trend changes using MACD crossovers and histogram",
            backstory="You are an expert in MACD analysis, known for identifying early trend reversals."
        )
    
    def calculate_macd(
        self,
        prices: pd.Series,
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> tuple:
        """Calculate MACD, signal line, and histogram."""
        ema_fast = prices.ewm(span=fast_period, adjust=False).mean()
        ema_slow = prices.ewm(span=slow_period, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using MACD."""
        candles = market_data.get("candles", [])
        if len(candles) < 35:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for MACD calculation",
                features={"macd": None, "signal": None, "histogram": None}
            )
        
        df = pd.DataFrame(candles)
        df = df.sort_values("normalized_timestamp")
        closes = df["close"]
        
        # Calculate MACD
        macd_line, signal_line, histogram = self.calculate_macd(closes)
        
        current_macd = macd_line.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_histogram = histogram.iloc[-1]
        prev_macd = macd_line.iloc[-2] if len(macd_line) > 1 else current_macd
        prev_signal = signal_line.iloc[-2] if len(signal_line) > 1 else current_signal
        prev_histogram = histogram.iloc[-2] if len(histogram) > 1 else current_histogram
        
        # Check for bullish/bearish crossover
        bullish_cross = prev_macd <= prev_signal and current_macd > current_signal
        bearish_cross = prev_macd >= prev_signal and current_macd < current_signal
        
        # Determine vote
        if bullish_cross and current_histogram > 0:
            vote = "BUY"
            confidence = 0.8
            explanation = f"Bullish MACD crossover: MACD crossed above signal line. Histogram: {current_histogram:.4f}"
        elif bearish_cross and current_histogram < 0:
            vote = "SELL"
            confidence = 0.8
            explanation = f"Bearish MACD crossover: MACD crossed below signal line. Histogram: {current_histogram:.4f}"
        elif current_macd > current_signal and current_histogram > prev_histogram:
            # Bullish momentum increasing
            vote = "BUY"
            confidence = 0.65
            explanation = f"Bullish MACD momentum: MACD above signal, histogram increasing. Histogram: {current_histogram:.4f}"
        elif current_macd < current_signal and current_histogram < prev_histogram:
            # Bearish momentum increasing
            vote = "SELL"
            confidence = 0.65
            explanation = f"Bearish MACD momentum: MACD below signal, histogram decreasing. Histogram: {current_histogram:.4f}"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"MACD neutral: MACD={current_macd:.4f}, Signal={current_signal:.4f}, Histogram={current_histogram:.4f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "macd": float(current_macd),
                "signal": float(current_signal),
                "histogram": float(current_histogram),
                "bullish_cross": bullish_cross,
                "bearish_cross": bearish_cross
            }
        )

