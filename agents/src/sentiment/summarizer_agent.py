"""
Document Summarizer Agent with RAG.
"""
from typing import Dict, Any, List, Optional
import os
from src.base_agent import BaseTradingAgent
from src.schemas import AgentVoteMessage


class DocumentSummarizerAgent(BaseTradingAgent):
    """Agent that summarizes documents using LLM + RAG."""
    
    def __init__(self):
        super().__init__(
            agent_id="summarizer-agent-v1",
            name="Document Summarizer",
            role="Document Analyst specializing in financial document summarization",
            goal="Summarize long financial documents and extract key insights using RAG",
            backstory="You are an expert at distilling complex financial information into actionable insights."
        )
        self.llm_api_key = os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
        self.use_rag = os.getenv("ENABLE_RAG", "true").lower() == "true"
    
    async def query_vector_db(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Query vector database for relevant context (RAG)."""
        # TODO: Implement actual vector DB query (Pinecone/Milvus)
        # For now, return empty list
        return []
    
    async def summarize_with_llm(self, text: str, context: List[Dict[str, Any]] = None) -> str:
        """Summarize text using LLM."""
        # TODO: Implement actual LLM call (OpenAI/Anthropic)
        # For now, return simple summary
        if not text:
            return "No content to summarize."
        
        # Simple fallback summarization
        sentences = text.split(". ")
        if len(sentences) > 3:
            summary = ". ".join(sentences[:3]) + "."
        else:
            summary = text
        
        return summary
    
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """Analyze and summarize documents."""
        news_items = market_data.get("news_items", [])
        documents = market_data.get("documents", [])
        
        if not news_items and not documents:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="No documents available for summarization",
                features={"summary": None, "document_count": 0}
            )
        
        # Combine all text
        all_text = []
        for item in news_items + documents:
            text = item.get("content") or item.get("headline", "")
            if text:
                all_text.append(text)
        
        if not all_text:
            return self.create_vote_message(
                cycle_id=market_data.get("cycle_id", "unknown"),
                symbol=market_data.get("symbol", "XAUUSD"),
                timeframe=market_data.get("timeframe", "1m"),
                vote="NEUTRAL",
                confidence=0.0,
                explanation="No text content found in documents",
                features={"summary": None, "document_count": len(news_items) + len(documents)}
            )
        
        # Query vector DB for context (RAG)
        query = " ".join(all_text[:200])  # First 200 chars as query
        context = []
        if self.use_rag:
            context = await self.query_vector_db(query)
        
        # Summarize
        full_text = " ".join(all_text)
        summary = await self.summarize_with_llm(full_text, context)
        
        # Simple sentiment from summary
        summary_lower = summary.lower()
        bullish_keywords = ["bullish", "gain", "rise", "growth", "positive", "up"]
        bearish_keywords = ["bearish", "fall", "decline", "negative", "down", "drop"]
        
        bullish_count = sum(1 for kw in bullish_keywords if kw in summary_lower)
        bearish_count = sum(1 for kw in bearish_keywords if kw in summary_lower)
        
        if bullish_count > bearish_count:
            vote = "BUY"
            confidence = 0.5
            explanation = f"Summary suggests bullish sentiment. Summary: {summary[:100]}..."
        elif bearish_count > bullish_count:
            vote = "SELL"
            confidence = 0.5
            explanation = f"Summary suggests bearish sentiment. Summary: {summary[:100]}..."
        else:
            vote = "NEUTRAL"
            confidence = 0.3
            explanation = f"Summary is neutral. Summary: {summary[:100]}..."
        
        return self.create_vote_message(
            cycle_id=market_data.get("cycle_id", "unknown"),
            symbol=market_data.get("symbol", "XAUUSD"),
            timeframe=market_data.get("timeframe", "1m"),
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features={
                "summary": summary,
                "document_count": len(news_items) + len(documents),
                "context_count": len(context),
                "bullish_keywords": bullish_count,
                "bearish_keywords": bearish_count
            }
        )

