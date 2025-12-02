"""
FinBERT Sentiment Agent.
"""
from typing import Dict, Any, Optional
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class FinBERTAgent(BaseTradingAgent):
    """Agent that analyzes sentiment using FinBERT."""
    
    def __init__(self):
        super().__init__(
            agent_id="finbert-agent-v1",
            name="FinBERT Sentiment Analyst",
            role="Sentiment Analyst specializing in financial text analysis",
            goal="Analyze news headlines and financial documents for sentiment to predict market direction",
            backstory="You are an expert in financial NLP, using FinBERT to extract sentiment from financial news."
        )
        self.tokenizer = None
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load FinBERT model (lazy loading)."""
        try:
            model_name = "ProsusAI/finbert"
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            self.model.eval()
        except Exception as e:
            print(f"Warning: Could not load FinBERT model: {e}. Using fallback.")
            self.model = None
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """Analyze sentiment of text using FinBERT."""
        if self.model is None or self.tokenizer is None:
            # Fallback: simple keyword-based sentiment
            positive_words = ["bullish", "gain", "rise", "up", "positive", "growth"]
            negative_words = ["bearish", "fall", "drop", "down", "negative", "decline"]
            
            text_lower = text.lower()
            pos_count = sum(1 for word in positive_words if word in text_lower)
            neg_count = sum(1 for word in negative_words if word in text_lower)
            
            if pos_count > neg_count:
                return {"positive": 0.6, "negative": 0.2, "neutral": 0.2}
            elif neg_count > pos_count:
                return {"positive": 0.2, "negative": 0.6, "neutral": 0.2}
            else:
                return {"positive": 0.33, "negative": 0.33, "neutral": 0.34}
        
        # Use FinBERT
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probs = torch.softmax(logits, dim=-1)
        
        # FinBERT labels: positive, negative, neutral
        sentiment_scores = {
            "positive": float(probs[0][0]),
            "negative": float(probs[0][1]),
            "neutral": float(probs[0][2])
        }
        
        return sentiment_scores
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze sentiment from news items."""
        news_items = market_data.get("news_items", [])
        if not news_items:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="No news items available for sentiment analysis",
                features={"sentiment_scores": None, "news_count": 0}
            )
        
        # Analyze all news items
        all_sentiments = []
        for news in news_items:
            text = news.get("headline", "") + " " + news.get("content", "")
            if text.strip():
                sentiment = self.analyze_sentiment(text)
                all_sentiments.append(sentiment)
        
        if not all_sentiments:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="No valid news text for sentiment analysis",
                features={"sentiment_scores": None, "news_count": len(news_items)}
            )
        
        # Aggregate sentiments
        avg_positive = sum(s["positive"] for s in all_sentiments) / len(all_sentiments)
        avg_negative = sum(s["negative"] for s in all_sentiments) / len(all_sentiments)
        avg_neutral = sum(s["neutral"] for s in all_sentiments) / len(all_sentiments)
        
        # Determine vote
        sentiment_diff = avg_positive - avg_negative
        
        if sentiment_diff > 0.2:
            vote = "BUY"
            confidence = min(0.8, 0.5 + abs(sentiment_diff) * 1.5)
            explanation = f"Positive sentiment detected. Positive: {avg_positive:.2f}, Negative: {avg_negative:.2f} (from {len(news_items)} news items)"
        elif sentiment_diff < -0.2:
            vote = "SELL"
            confidence = min(0.8, 0.5 + abs(sentiment_diff) * 1.5)
            explanation = f"Negative sentiment detected. Positive: {avg_positive:.2f}, Negative: {avg_negative:.2f} (from {len(news_items)} news items)"
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"Neutral sentiment. Positive: {avg_positive:.2f}, Negative: {avg_negative:.2f}, Neutral: {avg_neutral:.2f}"
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "sentiment_scores": {
                    "positive": float(avg_positive),
                    "negative": float(avg_negative),
                    "neutral": float(avg_neutral)
                },
                "news_count": len(news_items),
                "sentiment_diff": float(sentiment_diff)
            }
        )

