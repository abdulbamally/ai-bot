"""
MT5 Bridge Service - MetaApi and MT5 Python API integration.
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import logging
from datetime import datetime
import uuid

# Try to import MetaApi
try:
    from metaapi_cloud_sdk import MetaApi
except ImportError:
    MetaApi = None

# Try to import MT5
try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MT5 Bridge Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExecutionRequest(BaseModel):
    """Execution request model."""
    request_id: str
    user_account_id: str
    decision_id: str
    symbol: str
    side: str  # BUY or SELL
    volume: float
    type: str = "market"  # market or limit
    sl: Optional[float] = None
    tp: Optional[float] = None
    max_slippage_pips: int = 5
    trace_id: str


class ExecutionResponse(BaseModel):
    """Execution response model."""
    request_id: str
    status: str
    ticket: Optional[int] = None
    price: Optional[float] = None
    slippage_pips: Optional[float] = None
    error: Optional[str] = None
    trace_id: str


class MT5Bridge:
    """MT5 Bridge implementation."""
    
    def __init__(self):
        self.metaapi_api_key = os.getenv("METAAPI_API_KEY")
        self.metaapi_account_id = os.getenv("METAAPI_ACCOUNT_ID")
        self.use_metaapi = self.metaapi_api_key is not None
        
        if self.use_metaapi and MetaApi:
            try:
                self.metaapi = MetaApi(self.metaapi_api_key)
                logger.info("MetaApi initialized")
            except Exception as e:
                logger.error(f"Failed to initialize MetaApi: {e}")
                self.use_metaapi = False
        
        # Initialize MT5 Python API as fallback
        if mt5 and not self.use_metaapi:
            if mt5.initialize():
                logger.info("MT5 Python API initialized")
            else:
                logger.warning("MT5 Python API initialization failed")
    
    async def execute_trade_metaapi(
        self,
        account_id: str,
        symbol: str,
        side: str,
        volume: float,
        sl: Optional[float] = None,
        tp: Optional[float] = None
    ) -> Dict[str, Any]:
        """Execute trade using MetaApi."""
        if not self.use_metaapi or not MetaApi:
            raise Exception("MetaApi not available")
        
        try:
            account = await self.metaapi.metatrader_account_api.get_account(account_id)
            
            # Determine order type
            order_type = "buy" if side == "BUY" else "sell"
            
            # Build order request
            order_request = {
                "symbol": symbol,
                "volume": volume,
                "action": "ORDER_TYPE_MARKET",
                "type": order_type.upper(),
            }
            
            if sl:
                order_request["stopLoss"] = sl
            if tp:
                order_request["takeProfit"] = tp
            
            # Execute order
            result = await account.create_market_order(order_request)
            
            return {
                "ticket": result.get("orderId"),
                "price": result.get("openPrice"),
                "slippage_pips": 0.0,  # MetaApi handles slippage
                "status": "filled"
            }
        
        except Exception as e:
            logger.error(f"MetaApi execution error: {e}")
            raise
    
    async def execute_trade_mt5(
        self,
        symbol: str,
        side: str,
        volume: float,
        sl: Optional[float] = None,
        tp: Optional[float] = None,
        max_slippage_pips: int = 5
    ) -> Dict[str, Any]:
        """Execute trade using MT5 Python API."""
        if not mt5:
            raise Exception("MT5 Python API not available")
        
        try:
            # Get symbol info
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                raise Exception(f"Symbol {symbol} not found")
            
            # Calculate slippage
            point = symbol_info.point
            slippage = max_slippage_pips * point * 10  # Convert pips to points
            
            # Get current price
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                raise Exception(f"Failed to get tick for {symbol}")
            
            # Determine order type
            if side == "BUY":
                price = tick.ask
                order_type = mt5.ORDER_TYPE_BUY
            else:  # SELL
                price = tick.bid
                order_type = mt5.ORDER_TYPE_SELL
            
            # Build request
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": order_type,
                "price": price,
                "deviation": int(slippage / point),
                "magic": 234000,
                "comment": "AI Trading Bot",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            if sl:
                request["sl"] = sl
            if tp:
                request["tp"] = tp
            
            # Send order
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                raise Exception(f"Order failed: {result.retcode} - {result.comment}")
            
            # Calculate actual slippage
            executed_price = result.price
            expected_price = price
            slippage_pips = abs(executed_price - expected_price) / (point * 10)
            
            return {
                "ticket": result.order,
                "price": executed_price,
                "slippage_pips": slippage_pips,
                "status": "filled"
            }
        
        except Exception as e:
            logger.error(f"MT5 execution error: {e}")
            raise


bridge = MT5Bridge()


@app.post("/execute", response_model=ExecutionResponse)
async def execute_trade(request: ExecutionRequest):
    """Execute a trade."""
    try:
        # Determine which method to use
        if bridge.use_metaapi:
            result = await bridge.execute_trade_metaapi(
                account_id=request.user_account_id,
                symbol=request.symbol,
                side=request.side,
                volume=request.volume,
                sl=request.sl,
                tp=request.tp
            )
        else:
            result = await bridge.execute_trade_mt5(
                symbol=request.symbol,
                side=request.side,
                volume=request.volume,
                sl=request.sl,
                tp=request.tp,
                max_slippage_pips=request.max_slippage_pips
            )
        
        return ExecutionResponse(
            request_id=request.request_id,
            status="success",
            ticket=result.get("ticket"),
            price=result.get("price"),
            slippage_pips=result.get("slippage_pips", 0.0),
            trace_id=request.trace_id
        )
    
    except Exception as e:
        logger.error(f"Execution error: {e}", exc_info=True)
        return ExecutionResponse(
            request_id=request.request_id,
            status="failed",
            error=str(e),
            trace_id=request.trace_id
        )


@app.get("/health")
async def health():
    """Health check endpoint."""
    mt5_available = False
    if mt5:
        # Check if already initialized, don't re-initialize
        try:
            mt5_available = mt5.terminal_info() is not None
        except:
            mt5_available = False
    
    return {
        "status": "healthy",
        "metaapi_available": bridge.use_metaapi,
        "mt5_available": mt5_available
    }


@app.get("/accounts/{account_id}/balance")
async def get_balance(account_id: str):
    """Get account balance."""
    # TODO: Implement account balance retrieval
    return {"balance": 0.0, "equity": 0.0, "margin": 0.0}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)

