"""
MarketLens Alerts Router
========================
WebSocket endpoint for real-time alert streaming.
"""

from fastapi import APIRouter, WebSocket, Depends
from services.websocket_manager import WebSocketManager

router = APIRouter(prefix="/ws", tags=["websocket"])

# Global WebSocket manager instance
ws_manager = WebSocketManager()


def get_ws_manager() -> WebSocketManager:
    """Dependency to get WebSocket manager."""
    return ws_manager


@router.websocket("/alerts")
async def websocket_alerts(websocket: WebSocket):
    """
    WebSocket endpoint for real-time alert streaming.
    
    Payload format:
    {
        "type": "alert",
        "ticker": "SBIN",
        "z_score": 3.4,
        "narrative": "...",
        "timestamp": "ISO-8601",
        "price": 825.50,
        "direction": "UP",
        "delta_percent": 4.25,
        "spacy_entities": {...}
    }
    """
    await ws_manager.handle_connection(websocket)


@router.get("/status")
async def websocket_status():
    """Get WebSocket connection status."""
    return {
        "active_connections": ws_manager.connection_count,
        "status": "operational"
    }
