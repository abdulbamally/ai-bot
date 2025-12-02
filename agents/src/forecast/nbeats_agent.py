"""
N-BEATS Forecast Agent.
"""
from typing import Dict, Any
import requests
import os
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class NBEATSAgent(BaseTradingAgent):
    """Agent that uses N-BEATS model for price forecasting."""
    
    def __init__(self):
        super().__init__(
            agent_id="nbeats-agent-v1",
            name="N-BEATS Forecast Analyst",
            role="ML Forecast Analyst specializing in N-BEATS predictions",
            goal="Generate probabilistic price forecasts using N-BEATS to predict future price movements",
            backstory="You are an expert in interpretable time-series forecasting using N-BEATS architecture."
        )
        self.model_server_url = os.getenv("MODEL_SERVER_URL", "http://model-server:8007")
    
    async def get_forecast(self, candles: list, horizon: int = 24) -> Dict[str, Any]:
        """Get forecast from N-BEATS model server."""
        try:
            import pandas as pd
            df = pd.DataFrame(candles)
            df = df.sort_values("normalized_timestamp")
            
            # Extract close prices
            close_prices = df["close"].tolist()[-100:]
            
            # Call model server
            response = requests.post(
                f"{self.model_server_url}/forecast/nbeats",
                json={
                    "series": close_prices,
                    "horizon": horizon
                },
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return self._fallback_forecast(df)
        
        except Exception as e:
            print(f"Error calling N-BEATS model: {e}")
            import pandas as pd
            df = pd.DataFrame(candles)
            return self._fallback_forecast(df)
    
    def _fallback_forecast(self, df) -> Dict[str, Any]:
        """Simple fallback forecast."""
        if len(df) < 10:
            return {
                "forecast": [df["close"].iloc[-1]] * 24,
                "confidence": 0.3,
                "trend": "neutral"
            }
        
        # Linear trend extrapolation
        recent_prices = df["close"].iloc[-20:]
        import numpy as np
        x = np.arange(len(recent_prices))
        coeffs = np.polyfit(x, recent_prices, 1)
        
        current_price = df["close"].iloc[-1]
        forecast = []
        for i in range(24):
            forecast.append(coeffs[0] * (len(recent_prices) + i) + coeffs[1])
        
        trend = "up" if coeffs[0] > 0 else "down"
        
        return {
            "forecast": forecast,
            "confidence": 0.4,
            "trend": trend,
            "trend_slope": float(coeffs[0])
        }
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using N-BEATS forecast."""
        candles = market_data.get("candles", [])
        if len(candles) < 50:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for N-BEATS forecast",
                features={"forecast": None}
            )
        
        # Get forecast
        forecast_result = await self.get_forecast(candles, horizon=24)
        
        forecast_prices = forecast_result.get("forecast", [])
        if not forecast_prices:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Failed to generate forecast",
                features={"forecast": None}
            )
        
        import pandas as pd
        df = pd.DataFrame(candles)
        current_price = df["close"].iloc[-1]
        
        # Compare forecast
        short_term = forecast_prices[5] if len(forecast_prices) > 5 else forecast_prices[0]
        long_term = forecast_prices[-1] if forecast_prices else current_price
        
        price_change_pct = (long_term - current_price) / current_price
        forecast_confidence = forecast_result.get("confidence", 0.5)
        
        # Determine vote
        if price_change_pct > 0.002:
            vote = "BUY"
            confidence = min(0.8, forecast_confidence + 0.2)
            explanation = f"N-BEATS forecast predicts {price_change_pct*100:.2f}% increase. Current: {current_price:.2f}, Forecast: {long_term:.2f}"
        elif price_change_pct < -0.002:
            vote = "SELL"
            confidence = min(0.8, forecast_confidence + 0.2)
            explanation = f"N-BEATS forecast predicts {abs(price_change_pct)*100:.2f}% decrease. Current: {current_price:.2f}, Forecast: {long_term:.2f}"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"N-BEATS forecast is neutral. Current: {current_price:.2f}, Forecast: {long_term:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "forecast": forecast_prices[:10],
                "forecast_horizon": 24,
                "current_price": float(current_price),
                "forecast_price": float(long_term),
                "price_change_pct": float(price_change_pct * 100),
                "model_confidence": float(forecast_confidence),
                "trend": forecast_result.get("trend", "unknown")
            }
        )

