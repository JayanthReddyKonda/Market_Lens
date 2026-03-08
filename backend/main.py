"""
MarketLens - Real-Time Event-to-Price Causal Engine
====================================================

A sophisticated market anomaly detection system that combines:
- Z-score based statistical anomaly detection
- Regex-based financial entity extraction
- AI narrative generation using Google Gemini
- Real-time WebSocket alert streaming
- PostgreSQL persistence

Author: MarketLens Team (Webathon 4.0)
Version: 1.0.0
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from models.database import init_db, close_db
from routers import alerts_router, analysis_router, market_router, filings_router
from routers.alerts import ws_manager
from services.background_poller import BackgroundPoller, set_poller
from services.nse_scraper import get_scraper

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown events:
    - Database initialization
    - Background poller startup
    - Graceful shutdown
    """
    # ===== STARTUP =====
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise
    
    # Initialize and start background poller
    poller = BackgroundPoller(ws_manager=ws_manager)
    set_poller(poller)
    await poller.start()
    logger.info("Background poller started")
    
    # Initialize NSE scraper (pre-warm session)
    scraper = get_scraper()
    logger.info("NSE scraper initialized")
    
    yield  # Application running
    
    # ===== SHUTDOWN =====
    logger.info("Shutting down MarketLens...")
    
    # Stop background poller
    await poller.stop()
    
    # Close NSE scraper
    await scraper.close()
    
    # Close WebSocket connections
    await ws_manager.close_all()
    
    # Close database connections
    await close_db()
    
    logger.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="""
    ## MarketLens - Real-Time Event-to-Price Causal Engine
    
    A sophisticated market anomaly detection system that:
    
    * **Detects** statistical anomalies using Z-score analysis
    * **Extracts** financial entities using regex patterns
    * **Generates** causal narratives using Google Gemini
    * **Streams** real-time alerts via WebSocket
    
    ### Key Endpoints
    
    - `GET /api/market/tickers` - List monitored tickers
    - `POST /api/analysis/ticker` - Analyze a single ticker
    - `WS /ws/alerts` - Real-time alert stream
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unhandled exceptions gracefully."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


# Include routers
app.include_router(alerts_router)
app.include_router(analysis_router)
app.include_router(market_router)
app.include_router(filings_router)


# Health check endpoint
@app.get("/health", tags=["system"])
async def health_check():
    """
    Health check endpoint for load balancers and monitoring.
    
    Returns system status and component health.
    """
    from services.background_poller import get_poller
    
    poller = get_poller()
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.APP_VERSION,
        "components": {
            "database": "connected",
            "websocket": {
                "status": "operational",
                "connections": ws_manager.connection_count
            },
            "poller": {
                "status": "running" if poller and poller.is_running else "stopped"
            }
        }
    }


# Root endpoint
@app.get("/", tags=["system"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
        "websocket": "/ws/alerts"
    }


# Manual poll trigger (for testing)
@app.post("/api/system/poll", tags=["system"])
async def trigger_poll():
    """
    Manually trigger a poll cycle.
    
    Useful for testing and development.
    """
    from services.background_poller import get_poller
    
    poller = get_poller()
    if not poller:
        return {"status": "error", "message": "Poller not initialized"}
    
    result = await poller.force_poll()
    return {"status": "success", "result": result}


# Application entry point for uvicorn
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
