"""
Execution Agent for trade execution.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
import httpx
import asyncio
import os
from src.schemas import ExecutionRequestMessage, DecisionCycleMessage


class ExecutionAgent:
    """Agent responsible for executing trades."""
    
    def __init__(self):
        self.mt5_bridge_url = os.getenv("MT5_BRIDGE_URL", "http://mt5-bridge:8006")
        self.max_slippage_pips = 5
        self.max_retries = 3
    
    async def execute_trade(
        self,
        decision: DecisionCycleMessage,
        user_account_id: str,
        volume: float,
        auto_trade_enabled: bool = False
    ) -> Dict[str, Any]:
        """
        Execute a trade based on decision.
        
        Args:
            decision: Decision cycle message
            user_account_id: User account ID
            volume: Trade volume
            auto_trade_enabled: Whether auto-trade is enabled
        
        Returns:
            Execution result
        """
        if not auto_trade_enabled:
            return {
                "status": "skipped",
                "reason": "Auto-trade not enabled",
                "decision_id": decision.cycle_id
            }
        
        if decision.decision == "NONE":
            return {
                "status": "skipped",
                "reason": "No trading decision",
                "decision_id": decision.cycle_id
            }
        
        # Create execution request
        request_id = str(uuid.uuid4())
        trace_id = str(uuid.uuid4())
        
        execution_request = ExecutionRequestMessage(
            request_id=request_id,
            user_account_id=user_account_id,
            decision_id=decision.cycle_id,
            symbol=decision.symbol,
            side=decision.decision,  # BUY or SELL
            volume=volume,
            type="market",
            sl=decision.sl,
            tp=decision.tp,
            max_slippage_pips=self.max_slippage_pips,
            trace_id=trace_id
        )
        
        # Call MT5 bridge with retry logic and exponential backoff
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.post(
                        f"{self.mt5_bridge_url}/execute",
                        json=execution_request.dict()
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        return {
                            "status": "success",
                            "request_id": request_id,
                            "mt5_ticket": result.get("ticket"),
                            "executed_price": result.get("price"),
                            "slippage_pips": result.get("slippage_pips", 0),
                            "decision_id": decision.cycle_id
                        }
                    else:
                        error_msg = response.text
                        if attempt < self.max_retries - 1:
                            # Exponential backoff: 2^attempt seconds
                            await asyncio.sleep(2 ** attempt)
                            continue  # Retry
                        return {
                            "status": "failed",
                            "error": error_msg,
                            "request_id": request_id,
                            "decision_id": decision.cycle_id
                        }
            
            except httpx.TimeoutException:
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                return {
                    "status": "failed",
                    "error": "Request timeout",
                    "request_id": request_id,
                    "decision_id": decision.cycle_id
                }
            except Exception as e:
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue  # Retry
                return {
                    "status": "failed",
                    "error": str(e),
                    "request_id": request_id,
                    "decision_id": decision.cycle_id
                }
        
        return {
            "status": "failed",
            "error": "Max retries exceeded",
            "request_id": request_id,
            "decision_id": decision.cycle_id
        }

