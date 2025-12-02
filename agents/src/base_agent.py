"""
Base agent class for CrewAI agents.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import uuid
from crewai import Agent, Task
from src.schemas import AgentVoteMessage


class BaseTradingAgent(ABC):
    """Base class for all trading agents."""
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        role: str,
        goal: str,
        backstory: str,
        verbose: bool = True
    ):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.verbose = verbose
        self.crewai_agent: Optional[Agent] = None
    
    def create_crewai_agent(self, tools: list = None) -> Agent:
        """Create CrewAI agent instance."""
        self.crewai_agent = Agent(
            role=self.role,
            goal=self.goal,
            backstory=self.backstory,
            verbose=self.verbose,
            tools=tools or [],
            allow_delegation=False,
        )
        return self.crewai_agent
    
    @abstractmethod
    async def analyze(self, market_data: Dict[str, Any]) -> AgentVoteMessage:
        """
        Analyze market data and produce a vote.
        
        Args:
            market_data: Market data (candles, ticks, etc.)
        
        Returns:
            AgentVoteMessage with vote and confidence
        """
        pass
    
    def create_vote_message(
        self,
        cycle_id: str,
        symbol: str,
        timeframe: str,
        vote: str,
        confidence: float,
        explanation: str,
        features: Dict[str, Any]
    ) -> AgentVoteMessage:
        """Create a standardized vote message."""
        return AgentVoteMessage(
            vote_id=str(uuid.uuid4()),
            agent_id=self.agent_id,
            symbol=symbol,
            timeframe=timeframe,
            cycle_id=cycle_id,
            vote=vote,
            confidence=confidence,
            explanation=explanation,
            features=features,
            provider_timestamp=datetime.now(timezone.utc),
            ingest_timestamp=datetime.now(timezone.utc)
        )

