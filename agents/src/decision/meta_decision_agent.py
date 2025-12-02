"""
Meta-Decision Aggregator Agent.
"""
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)
from datetime import datetime, timezone
import uuid
from src.schemas import DecisionCycleMessage, AgentVoteMessage


class MetaDecisionAgent:
    """Aggregates agent votes into final trading decisions."""
    
    def __init__(self):
        self.agent_weights = {
            "rsi-agent-v1": 0.15,
            "ema-agent-v1": 0.15,
            "macd-agent-v1": 0.15,
            "atr-agent-v1": 0.10,
            "volume-agent-v1": 0.10,
            "pattern-agent-v1": 0.10,
            "finbert-agent-v1": 0.10,
            "summarizer-agent-v1": 0.05,
            "tft-agent-v1": 0.05,
            "nbeats-agent-v1": 0.05,
        }
        self.min_confidence_threshold = 0.5
        self.min_agents_required = 3
    
    def aggregate_votes(self, votes: List[AgentVoteMessage]) -> DecisionCycleMessage:
        """
        Aggregate agent votes into a decision.
        
        Args:
            votes: List of agent vote messages
        
        Returns:
            DecisionCycleMessage with aggregated decision
        """
        if not votes:
            return self._create_neutral_decision("No agent votes received", votes)
        
        if len(votes) < self.min_agents_required:
            return self._create_neutral_decision(
                f"Insufficient votes: {len(votes)} < {self.min_agents_required}",
                votes
            )
        
        # Weighted aggregation
        buy_score = 0.0
        sell_score = 0.0
        total_weight = 0.0
        
        rationale = []
        
        for vote in votes:
            weight = self.agent_weights.get(vote.agent_id, 0.05)
            weighted_confidence = vote.confidence * weight
            
            if vote.vote == "BUY":
                buy_score += weighted_confidence
            elif vote.vote == "SELL":
                sell_score += weighted_confidence
            
            total_weight += weight
            
            rationale.append({
                "agent_id": vote.agent_id,
                "vote": vote.vote,
                "confidence": vote.confidence,
                "explanation": vote.explanation,
                "weight": weight
            })
        
        # Normalize scores
        if total_weight > 0:
            buy_score /= total_weight
            sell_score /= total_weight
        
        # Determine decision
        decision_diff = buy_score - sell_score
        max_confidence = max(buy_score, sell_score)
        
        if max_confidence < self.min_confidence_threshold:
            return self._create_neutral_decision(
                f"Confidence too low: {max_confidence:.2f} < {self.min_confidence_threshold}",
                votes,
                rationale
            )
        
        if decision_diff > 0.1:  # Buy signal stronger
            decision = "BUY"
            confidence = buy_score
        elif decision_diff < -0.1:  # Sell signal stronger
            decision = "SELL"
            confidence = sell_score
        else:
            decision = "NONE"
            confidence = max_confidence
        
        # Calculate entry, SL, TP (simplified)
        # In production, these would be calculated based on ATR, support/resistance, etc.
        entry_price = None
        sl = None
        tp = None
        
        if decision in ["BUY", "SELL"]:
            # Get current price from latest candle in votes
            current_price = None
            for vote in votes:
                if vote.features and "price" in vote.features:
                    current_price = vote.features["price"]
                    break
                # Fallback: try to get from candles if available in market_data
            if current_price is None:
                # Use a safe default if no price found
                current_price = 2320.0
                logger.warning("No price found in agent features, using default")
            
            if decision == "BUY":
                entry_price = current_price
                sl = current_price * 0.998  # 0.2% stop loss
                tp = current_price * 1.004  # 0.4% take profit
            else:  # SELL
                entry_price = current_price
                sl = current_price * 1.002  # 0.2% stop loss
                tp = current_price * 0.996  # 0.4% take profit
        
        cycle_id = str(uuid.uuid4())
        
        return DecisionCycleMessage(
            cycle_id=cycle_id,
            symbol=votes[0].symbol if votes else "XAUUSD",
            timeframe=votes[0].timeframe if votes else "1m",
            decision=decision,
            confidence=confidence,
            entry_price=entry_price,
            sl=sl,
            tp=tp,
            rationale=rationale,
            created_at=datetime.now(timezone.utc)
        )
    
    def _create_neutral_decision(
        self,
        reason: str,
        votes: List[AgentVoteMessage],
        rationale: List[Dict[str, Any]] = None
    ) -> DecisionCycleMessage:
        """Create a neutral decision."""
        if rationale is None:
            rationale = [
                {
                    "agent_id": vote.agent_id,
                    "vote": vote.vote,
                    "confidence": vote.confidence,
                    "explanation": vote.explanation
                }
                for vote in votes
            ]
        
        cycle_id = str(uuid.uuid4())
        
        return DecisionCycleMessage(
            cycle_id=cycle_id,
            symbol=votes[0].symbol if votes else "XAUUSD",
            timeframe=votes[0].timeframe if votes else "1m",
            decision="NONE",
            confidence=0.0,
            entry_price=None,
            sl=None,
            tp=None,
            rationale=rationale,
            created_at=datetime.now(timezone.utc)
        )

