"""
MarketLens WebSocket Manager
============================
Manages WebSocket connections for real-time alert streaming.
Supports multiple concurrent clients with broadcast capability.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Set, Optional
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Manages WebSocket connections for real-time alert streaming.
    
    Features:
    - Multiple client support
    - Automatic cleanup on disconnect
    - Broadcast to all connected clients
    - Connection health monitoring
    """
    
    def __init__(self):
        """Initialize the WebSocket manager."""
        self._connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()
        logger.info("WebSocketManager initialized")
    
    @property
    def connection_count(self) -> int:
        """Get current number of active connections."""
        return len(self._connections)
    
    async def connect(self, websocket: WebSocket) -> None:
        """
        Accept and register a new WebSocket connection.
        
        Args:
            websocket: FastAPI WebSocket instance
        """
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)
        
        logger.info(
            f"WebSocket connected. Total connections: {self.connection_count}"
        )
        
        # Send welcome message
        await self._send_to_socket(websocket, {
            "type": "connection",
            "status": "connected",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Connected to MarketLens alert stream"
        })
    
    async def disconnect(self, websocket: WebSocket) -> None:
        """
        Remove a WebSocket connection.
        
        Args:
            websocket: WebSocket to remove
        """
        async with self._lock:
            self._connections.discard(websocket)
        
        logger.info(
            f"WebSocket disconnected. Total connections: {self.connection_count}"
        )
    
    async def _send_to_socket(
        self,
        websocket: WebSocket,
        data: dict
    ) -> bool:
        """
        Send data to a specific WebSocket.
        
        Args:
            websocket: Target WebSocket
            data: Data dictionary to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            await websocket.send_json(data)
            return True
        except Exception as e:
            logger.error(f"Error sending to WebSocket: {e}")
            return False
    
    async def broadcast(self, data: dict) -> int:
        """
        Broadcast data to all connected clients.
        
        Args:
            data: Data dictionary to broadcast
            
        Returns:
            Number of successful sends
        """
        if not self._connections:
            return 0
        
        # Copy connections to avoid modification during iteration
        async with self._lock:
            connections = list(self._connections)
        
        # Track failed connections for cleanup
        failed = []
        success_count = 0
        
        for websocket in connections:
            try:
                await websocket.send_json(data)
                success_count += 1
            except Exception as e:
                logger.error(f"Broadcast error: {e}")
                failed.append(websocket)
        
        # Cleanup failed connections
        if failed:
            async with self._lock:
                for ws in failed:
                    self._connections.discard(ws)
            logger.info(f"Removed {len(failed)} dead connections")
        
        logger.debug(
            f"Broadcast to {success_count}/{len(connections)} clients"
        )
        return success_count
    
    async def broadcast_alert(
        self,
        ticker: str,
        z_score: float,
        narrative: str,
        price: float,
        direction: str,
        delta_percent: float,
        entities: Optional[dict] = None,
        timestamp: Optional[datetime] = None,
        event_id: Optional[str] = None
    ) -> int:
        """
        Broadcast a market alert to all connected clients.
        
        Args:
            ticker: Stock ticker symbol
            z_score: Calculated Z-score
            narrative: Gemini-generated narrative
            price: Current price
            direction: Price direction
            delta_percent: Percentage change
            entities: Extracted entities
            timestamp: Event timestamp (uses current time if not provided)
            event_id: Unique event ID for deduplication
            
        Returns:
            Number of clients notified
        """
        ts = timestamp or datetime.utcnow()
        # Generate event_id from ticker + timestamp (rounded to second)
        ts_str = ts.strftime("%Y%m%d%H%M%S")
        eid = event_id or f"{ticker}_{ts_str}"
        
        payload = {
            "type": "alert",
            "event_id": eid,
            "ticker": ticker,
            "z_score": round(z_score, 4),
            "narrative": narrative,
            "timestamp": ts.isoformat(),
            "price": round(price, 2),
            "direction": direction,
            "delta_percent": round(delta_percent, 2),
            "entities": entities or {}
        }
        
        return await self.broadcast(payload)
    
    async def broadcast_heartbeat(self) -> int:
        """
        Send heartbeat to all connected clients.
        
        Returns:
            Number of clients reached
        """
        return await self.broadcast({
            "type": "heartbeat",
            "timestamp": datetime.utcnow().isoformat(),
            "connections": self.connection_count
        })
    
    async def handle_connection(self, websocket: WebSocket) -> None:
        """
        Handle a WebSocket connection lifecycle.
        
        Args:
            websocket: FastAPI WebSocket instance
        """
        await self.connect(websocket)
        
        try:
            while True:
                # Wait for messages (mainly for ping/pong)
                data = await websocket.receive_text()
                
                # Handle ping messages
                if data == "ping":
                    await self._send_to_socket(websocket, {
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
        except WebSocketDisconnect:
            logger.info("Client disconnected normally")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            await self.disconnect(websocket)
    
    async def close_all(self) -> None:
        """Close all active WebSocket connections."""
        async with self._lock:
            for websocket in self._connections:
                try:
                    await websocket.close()
                except Exception:
                    pass
            self._connections.clear()
        
        logger.info("All WebSocket connections closed")
