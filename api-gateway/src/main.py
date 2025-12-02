"""
API Gateway - Main entry point for all API requests.
"""
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import httpx
import os
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Trading Bot API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Service URLs
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://auth:8001")
AGENTS_SERVICE_URL = os.getenv("AGENTS_SERVICE_URL", "http://agents:8003")
META_DECISION_URL = os.getenv("META_DECISION_URL", "http://meta-decision:8004")
EXECUTION_AGENT_URL = os.getenv("EXECUTION_AGENT_URL", "http://execution-agent:8005")
MT5_BRIDGE_URL = os.getenv("MT5_BRIDGE_URL", "http://mt5-bridge:8006")


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token with auth service."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AUTH_SERVICE_URL}/verify",
                headers={"Authorization": f"Bearer {credentials.credentials}"},
                timeout=5
            )
            if response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid token")
            return response.json()
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(status_code=401, detail="Token verification failed")


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "AI Trading Bot API Gateway", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


# Auth endpoints (proxy to auth service)
@app.post("/auth/login")
async def login(credentials: dict):
    """Login endpoint."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AUTH_SERVICE_URL}/login",
                json=credentials,
                timeout=5.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        logger.error(f"Auth service error: {e}")
        raise HTTPException(status_code=e.response.status_code, detail="Authentication failed")
    except httpx.RequestError as e:
        logger.error(f"Auth service connection error: {e}")
        raise HTTPException(status_code=503, detail="Auth service unavailable")


@app.post("/auth/register")
async def register(user_data: dict):
    """Register endpoint."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AUTH_SERVICE_URL}/register",
                json=user_data,
                timeout=5.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        logger.error(f"Auth service error: {e}")
        raise HTTPException(status_code=e.response.status_code, detail="Registration failed")
    except httpx.RequestError as e:
        logger.error(f"Auth service connection error: {e}")
        raise HTTPException(status_code=503, detail="Auth service unavailable")


# Trading endpoints
@app.get("/decisions/latest")
async def get_latest_decision(user=Depends(verify_token)):
    """Get latest trading decision."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{META_DECISION_URL}/latest",
                headers={"Authorization": f"Bearer {user.get('token')}"},
                timeout=5.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.RequestError as e:
        logger.error(f"Decision service error: {e}")
        raise HTTPException(status_code=503, detail="Decision service unavailable")


@app.get("/agent-votes")
async def get_agent_votes(cycle_id: Optional[str] = None, user=Depends(verify_token)):
    """Get agent votes for a decision cycle."""
    async with httpx.AsyncClient() as client:
        params = {"cycle_id": cycle_id} if cycle_id else {}
        response = await client.get(
            f"{AGENTS_SERVICE_URL}/votes",
            params=params,
            headers={"Authorization": f"Bearer {user.get('token')}"},
            timeout=5
        )
        return response.json()


@app.get("/trades")
async def get_trades(user=Depends(verify_token)):
    """Get user's trade history."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{EXECUTION_AGENT_URL}/trades",
            headers={"Authorization": f"Bearer {user.get('token')}"},
            timeout=5
        )
        return response.json()


@app.post("/trades/execute")
async def execute_trade(trade_request: dict, user=Depends(verify_token)):
    """Execute a trade."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{EXECUTION_AGENT_URL}/execute",
            json=trade_request,
            headers={"Authorization": f"Bearer {user.get('token')}"},
            timeout=10
        )
        return response.json()


@app.get("/account/balance")
async def get_balance(user=Depends(verify_token)):
    """Get account balance."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{MT5_BRIDGE_URL}/accounts/{user.get('account_id')}/balance",
            timeout=5
        )
        return response.json()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

