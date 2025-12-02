"""
TFT (Temporal Fusion Transformer) Forecast Agent.
"""
from typing import Dict, Any, Optional
import requests
import os
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class TFTForecastAgent(BaseTradingAgent):
    """Agent that uses TFT model for price forecasting."""
    
    def __init__(self):
        super().__init__(
            agent_id="tft-agent-v1",
            name="TFT Forecast Analyst",
            role="ML Forecast Analyst specializing in Temporal Fusion Transformer predictions",
            goal="Generate probabilistic price forecasts using TFT to predict future price movements",
            backstory="You are an expert in time-series forecasting using deep learning models."
        )
        self.model_server_url = os.getenv("MODEL_SERVER_URL", "http://model-server:8007")
    
    async def get_forecast(self, candles: list, horizon: int = 24) -> Dict[str, Any]:
        """Get forecast from TFT model server."""
        try:
            # Prepare data
            import pandas as pd
            df = pd.DataFrame(candles)
            df = df.sort_values("normalized_timestamp")
            
            # Extract features
            features = {
                "close": df["close"].tolist()[-100:],  # Last 100 candles
                "high": df["high"].tolist()[-100:],
                "low": df["low"].tolist()[-100:],
                "volume": df.get("volume", [0] * len(df)).tolist()[-100:] if "volume" in df.columns else None
            }
            
            # Call model server
            response = requests.post(
                f"{self.model_server_url}/forecast/tft",
                json={
                    "features": features,
                    "horizon": horizon
                },
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                # Fallback: simple trend-based forecast
                return self._fallback_forecast(df)
        
        except Exception as e:
            print(f"Error calling TFT model: {e}")
            # Fallback forecast
            import pandas as pd
            df = pd.DataFrame(candles)
            return self._fallback_forecast(df)
    
    def _fallback_forecast(self, df) -> Dict[str, Any]:
        """Simple fallback forecast based on trend."""
        if len(df) < 10:
            return {
                "forecast": [df["close"].iloc[-1]] * 24,
                "confidence": 0.3,
                "trend": "neutral"
            }
        
        # Simple moving average trend
        recent_prices = df["close"].iloc[-10:]
        trend = (recent_prices.iloc[-1] - recent_prices.iloc[0]) / recent_prices.iloc[0]
        
        current_price = df["close"].iloc[-1]
        forecast = []
        for i in range(24):
            forecast.append(current_price * (1 + trend * (i + 1) / 24))
        
        trend_direction = "up" if trend > 0.001 else "down" if trend < -0.001 else "neutral"
        
        return {
            "forecast": forecast,
            "confidence": 0.4,
            "trend": trend_direction,
            "trend_strength": abs(trend)
        }
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze market data using TFT forecast."""
        candles = market_data.get("candles", [])
        if len(candles) < 50:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="Insufficient data for TFT forecast",
                features={"forecast": None, "forecast_horizon": 24}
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
        
        # Get current price
        import pandas as pd
        df = pd.DataFrame(candles)
        current_price = df["close"].iloc[-1]
        
        # Compare forecast to current price
        short_term_forecast = forecast_prices[5] if len(forecast_prices) > 5 else forecast_prices[0]
        long_term_forecast = forecast_prices[-1] if forecast_prices else current_price
        
        price_change_pct = (long_term_forecast - current_price) / current_price
        forecast_confidence = forecast_result.get("confidence", 0.5)
        
        # Determine vote
        if price_change_pct > 0.002:  # 0.2% increase
            vote = "BUY"
            confidence = min(0.8, forecast_confidence + 0.2)
            explanation = f"TFT forecast predicts {price_change_pct*100:.2f}% price increase. Current: {current_price:.2f}, Forecast: {long_term_forecast:.2f}"
        elif price_change_pct < -0.002:  # 0.2% decrease
            vote = "SELL"
            confidence = min(0.8, forecast_confidence + 0.2)
            explanation = f"TFT forecast predicts {abs(price_change_pct)*100:.2f}% price decrease. Current: {current_price:.2f}, Forecast: {long_term_forecast:.2f}"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"TFT forecast is neutral. Current: {current_price:.2f}, Forecast: {long_term_forecast:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "forecast": forecast_prices[:10],  # First 10 forecast points
                "forecast_horizon": 24,
                "current_price": float(current_price),
                "forecast_price": float(long_term_forecast),
                "price_change_pct": float(price_change_pct * 100),
                "model_confidence": float(forecast_confidence),
                "trend": forecast_result.get("trend", "unknown")
            }
        )

