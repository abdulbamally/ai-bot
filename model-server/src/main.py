"""
Model Server for ML inference (TFT, N-BEATS, FinBERT).
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import numpy as np
import pandas as pd
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Model Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ForecastRequest(BaseModel):
    """Forecast request model."""
    features: Optional[Dict[str, List[float]]] = None
    series: Optional[List[float]] = None
    horizon: int = 24


class ForecastResponse(BaseModel):
    """Forecast response model."""
    forecast: List[float]
    confidence: float
    trend: str
    metadata: Optional[Dict[str, Any]] = None


class ModelRegistry:
    """Model registry and loader."""
    
    def __init__(self):
        self.models = {}
        self.s3_bucket = os.getenv("MODEL_S3_BUCKET", "ml-models")
    
    def load_model(self, model_name: str, model_type: str):
        """Load model from S3 or local cache."""
        # TODO: Implement actual model loading from S3
        # For now, return None (will use fallback)
        return None


registry = ModelRegistry()


def simple_tft_forecast(features: Dict[str, List[float]], horizon: int) -> ForecastResponse:
    """Simple TFT forecast (fallback)."""
    close_prices = features.get("close", [])
    if not close_prices:
        raise ValueError("No close prices provided")
    
    # Simple trend extrapolation
    recent = close_prices[-20:] if len(close_prices) >= 20 else close_prices
    x = np.arange(len(recent))
    y = np.array(recent)
    
    # Linear regression
    coeffs = np.polyfit(x, y, 1)
    
    # Forecast
    forecast = []
    for i in range(horizon):
        forecast.append(coeffs[0] * (len(recent) + i) + coeffs[1])
    
    trend = "up" if coeffs[0] > 0 else "down"
    confidence = 0.4
    
    return ForecastResponse(
        forecast=forecast,
        confidence=confidence,
        trend=trend,
        metadata={"method": "simple_trend", "slope": float(coeffs[0])}
    )


def simple_nbeats_forecast(series: List[float], horizon: int) -> ForecastResponse:
    """Simple N-BEATS forecast (fallback)."""
    if not series:
        raise ValueError("No series provided")
    
    # Simple moving average trend
    recent = series[-50:] if len(series) >= 50 else series
    ma_short = np.mean(recent[-10:])
    ma_long = np.mean(recent[-20:]) if len(recent) >= 20 else ma_short
    
    trend_slope = (ma_short - ma_long) / ma_long if ma_long > 0 else 0
    current_price = recent[-1]
    
    # Forecast
    forecast = []
    for i in range(horizon):
        forecast.append(current_price * (1 + trend_slope * (i + 1) / horizon))
    
    trend = "up" if trend_slope > 0 else "down"
    confidence = 0.4
    
    return ForecastResponse(
        forecast=forecast,
        confidence=confidence,
        trend=trend,
        metadata={"method": "simple_ma_trend", "trend_slope": float(trend_slope)}
    )


@app.post("/forecast/tft", response_model=ForecastResponse)
async def forecast_tft(request: ForecastRequest):
    """TFT forecast endpoint."""
    try:
        if not request.features:
            raise HTTPException(status_code=400, detail="Features required")
        
        # Try to load actual TFT model
        model = registry.load_model("tft", "TFT")
        
        if model is None:
            # Use fallback
            logger.warning("Using fallback TFT forecast")
            return simple_tft_forecast(request.features, request.horizon)
        
        # TODO: Implement actual TFT inference
        return simple_tft_forecast(request.features, request.horizon)
    
    except Exception as e:
        logger.error(f"TFT forecast error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/forecast/nbeats", response_model=ForecastResponse)
async def forecast_nbeats(request: ForecastRequest):
    """N-BEATS forecast endpoint."""
    try:
        if not request.series:
            raise HTTPException(status_code=400, detail="Series required")
        
        # Try to load actual N-BEATS model
        model = registry.load_model("nbeats", "NBEATS")
        
        if model is None:
            # Use fallback
            logger.warning("Using fallback N-BEATS forecast")
            return simple_nbeats_forecast(request.series, request.horizon)
        
        # TODO: Implement actual N-BEATS inference
        return simple_nbeats_forecast(request.series, request.horizon)
    
    except Exception as e:
        logger.error(f"N-BEATS forecast error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    """Health check."""
    return {"status": "healthy", "models_loaded": len(registry.models)}


@app.get("/models")
async def list_models():
    """List available models."""
    return {"models": list(registry.models.keys())}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)

