import sys
import os

# ── Windows Fixes ─────────────────────────────────────────────────────────────
# 1. Force UTF-8 output to prevent emoji/unicode crashes on cp1252 consoles
if sys.platform == "win32":
    os.environ.setdefault("PYTHONUTF8", "1")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# 2. Playwright scrapers run in ProcessPoolExecutor workers (see runner.py)
#    that create their own ProactorEventLoop. No policy change needed here.
import asyncio

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api import api
from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.services.cache_service import redis_cache
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager

limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    await redis_cache.connect()
    yield
    # Shutdown
    await close_mongo_connection()
    await redis_cache.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# Apply Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handler for database runtime errors (e.g., MongoDB down)
@app.exception_handler(RuntimeError)
async def runtime_error_handler(request: Request, exc: RuntimeError):
    if "Database client is not connected" in str(exc):
        return JSONResponse(
            status_code=503,
            content={"detail": "Service Unavailable: Database connection failed. Please try again later."},
        )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
    )

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint for Docker / Load Balancers"""
    return {"status": "ok", "version": "4.0"}

app.include_router(api.api_router, prefix=settings.API_V1_STR)
