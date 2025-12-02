"""
Market data normalization utilities.
"""
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import pytz
import logging

logger = logging.getLogger(__name__)


def normalize_timestamp(
    provider_timestamp: datetime,
    source_timezone: Optional[str] = None
) -> datetime:
    """
    Normalize timestamp to UTC.
    
    Args:
        provider_timestamp: Timestamp from provider
        source_timezone: Optional timezone string (e.g., 'US/Eastern')
    
    Returns:
        Normalized UTC datetime
    """
    if provider_timestamp.tzinfo is None:
        # Assume UTC if no timezone info
        if source_timezone:
            tz = pytz.timezone(source_timezone)
            provider_timestamp = tz.localize(provider_timestamp)
        else:
            provider_timestamp = provider_timestamp.replace(tzinfo=timezone.utc)
    
    return provider_timestamp.astimezone(timezone.utc)


def normalize_tick(
    raw_tick: Dict[str, Any],
    source_id: str,
    symbol: str = "XAUUSD"
) -> Dict[str, Any]:
    """
    Normalize raw tick data.
    
    Args:
        raw_tick: Raw tick data from provider
        source_id: Source identifier
        symbol: Trading symbol
    
    Returns:
        Normalized tick dictionary
    """
    provider_ts = raw_tick.get("timestamp") or raw_tick.get("time")
    if isinstance(provider_ts, str):
        provider_ts = datetime.fromisoformat(provider_ts.replace("Z", "+00:00"))
    elif isinstance(provider_ts, (int, float)):
        provider_ts = datetime.fromtimestamp(provider_ts, tz=timezone.utc)
    else:
        provider_ts = datetime.now(timezone.utc)
    
    normalized_ts = normalize_timestamp(provider_ts)
    
    # Validate and extract prices
    bid = float(raw_tick.get("bid", raw_tick.get("price", 0)))
    ask = float(raw_tick.get("ask", raw_tick.get("price", 0)))
    
    # Validate prices are positive
    if bid <= 0 or ask <= 0:
        raise ValueError(f"Invalid prices: bid={bid}, ask={ask}")
    
    # Validate bid < ask (normal market condition)
    if bid >= ask:
        logger.warning(f"Unusual spread: bid={bid} >= ask={ask}, using ask as bid")
        bid = ask - 0.01  # Small spread fallback
    
    return {
        "symbol": symbol,
        "bid": bid,
        "ask": ask,
        "volume": raw_tick.get("volume"),
        "provider_timestamp": provider_ts,
        "normalized_timestamp": normalized_ts,
        "source_id": source_id,
        "metadata": raw_tick.get("metadata", {})
    }

