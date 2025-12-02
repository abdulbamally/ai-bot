"""
Candle aggregation from ticks with late-tick handling (watermarks).
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict
import pandas as pd


class CandleAggregator:
    """Aggregates ticks into candles with watermark-based late-tick handling."""
    
    def __init__(self, timeframes: List[str] = ["1m", "5m", "1h"]):
        """
        Initialize aggregator.
        
        Args:
            timeframes: List of timeframes to aggregate (e.g., ["1m", "5m", "1h"])
        """
        self.timeframes = timeframes
        self.watermarks: Dict[str, Dict[str, datetime]] = defaultdict(dict)
        self.pending_ticks: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.watermark_delay = timedelta(seconds=30)  # 30s watermark delay
    
    def _parse_timeframe(self, timeframe: str) -> timedelta:
        """Parse timeframe string to timedelta."""
        unit = timeframe[-1]
        value = int(timeframe[:-1])
        
        if unit == "m":
            return timedelta(minutes=value)
        elif unit == "h":
            return timedelta(hours=value)
        elif unit == "d":
            return timedelta(days=value)
        else:
            raise ValueError(f"Unknown timeframe unit: {unit}")
    
    def _get_candle_start(self, timestamp: datetime, timeframe: str) -> datetime:
        """Get the start of the candle period for a given timestamp."""
        delta = self._parse_timeframe(timeframe)
        
        if timeframe.endswith("m"):
            # Round down to minute boundary
            rounded = timestamp.replace(second=0, microsecond=0)
            minutes = (rounded.minute // int(timeframe[:-1])) * int(timeframe[:-1])
            return rounded.replace(minute=minutes)
        elif timeframe.endswith("h"):
            # Round down to hour boundary
            hours = (timestamp.hour // int(timeframe[:-1])) * int(timeframe[:-1])
            return timestamp.replace(hour=hours, minute=0, second=0, microsecond=0)
        elif timeframe.endswith("d"):
            # Round down to day boundary
            return timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
        
        return timestamp
    
    def _update_watermark(self, symbol: str, timeframe: str, timestamp: datetime):
        """Update watermark for symbol/timeframe."""
        key = f"{symbol}:{timeframe}"
        current = self.watermarks[symbol].get(timeframe)
        if current is None or timestamp > current:
            self.watermarks[symbol][timeframe] = timestamp
    
    def _should_emit_candle(
        self,
        symbol: str,
        timeframe: str,
        candle_start: datetime,
        current_time: datetime
    ) -> bool:
        """Check if candle should be emitted based on watermark."""
        watermark = self.watermarks[symbol].get(timeframe)
        if watermark is None:
            return False
        
        # Emit if watermark has passed the candle end + delay
        candle_end = candle_start + self._parse_timeframe(timeframe)
        emit_threshold = candle_end + self.watermark_delay
        
        return watermark >= emit_threshold
    
    def add_tick(self, tick: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Add a tick and return any completed candles.
        
        Args:
            tick: Normalized tick data
        
        Returns:
            List of completed candle messages
        """
        symbol = tick["symbol"]
        timestamp = tick["normalized_timestamp"]
        # Use timezone-aware current time
        if timestamp.tzinfo:
            current_time = datetime.now(timestamp.tzinfo)
        else:
            from datetime import timezone
            current_time = datetime.now(timezone.utc)
        
        # Update watermarks
        for timeframe in self.timeframes:
            self._update_watermark(symbol, timeframe, timestamp)
        
        # Add tick to pending
        self.pending_ticks[symbol].append(tick)
        
        # Check for completed candles
        completed_candles = []
        
        for timeframe in self.timeframes:
            candle_start = self._get_candle_start(timestamp, timeframe)
            
            if self._should_emit_candle(symbol, timeframe, candle_start, current_time):
                candle = self._aggregate_candle(symbol, timeframe, candle_start)
                if candle:
                    completed_candles.append(candle)
                    # Remove processed ticks
                    self._cleanup_ticks(symbol, candle_start, timeframe)
        
        return completed_candles
    
    def _aggregate_candle(
        self,
        symbol: str,
        timeframe: str,
        candle_start: datetime
    ) -> Optional[Dict[str, Any]]:
        """Aggregate ticks into a candle."""
        candle_end = candle_start + self._parse_timeframe(timeframe)
        
        # Filter ticks in this candle period
        relevant_ticks = [
            t for t in self.pending_ticks[symbol]
            if candle_start <= t["normalized_timestamp"] < candle_end
        ]
        
        if not relevant_ticks:
            return None
        
        # Aggregate OHLC
        mid_prices = [(t["bid"] + t["ask"]) / 2 for t in relevant_ticks]
        volumes = [t.get("volume", 0) for t in relevant_ticks if t.get("volume")]
        
        candle = {
            "symbol": symbol,
            "timeframe": timeframe,
            "open": mid_prices[0],
            "high": max(mid_prices),
            "low": min(mid_prices),
            "close": mid_prices[-1],
            "volume": sum(volumes) if volumes else None,
            "provider_timestamp": candle_start,
            "normalized_timestamp": candle_start,
            "source_id": relevant_ticks[0]["source_id"],
            "metadata": {}
        }
        
        return candle
    
    def _cleanup_ticks(self, symbol: str, candle_start: datetime, timeframe: str):
        """Remove ticks that have been processed."""
        candle_end = candle_start + self._parse_timeframe(timeframe)
        
        # Keep only ticks after candle_end to prevent memory leaks
        # Also limit to last 1000 ticks per symbol as safety measure
        self.pending_ticks[symbol] = [
            t for t in self.pending_ticks[symbol]
            if t["normalized_timestamp"] >= candle_end
        ][-1000:]  # Limit to prevent unbounded growth

