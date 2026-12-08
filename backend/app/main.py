from contextlib import asynccontextmanager
import time
from collections import defaultdict
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import Base, engine
from app.api import analytics, assistant, auth, datasets, ml, reports, workspaces
from app.services.ai_providers import close_async_client

# Ensure tables exist in local SQLite/dev mode
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_async_client()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Multi-user cloud retail business intelligence, ML segmentation, forecasting & AI analytics API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory rate limiter (120 req/min per IP)
_rate_buckets: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = [t for t in _rate_buckets[client_ip] if now - t < 60.0]
    if len(window) >= 180:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please wait a moment."},
        )
    window.append(now)
    _rate_buckets[client_ip] = window
    return await call_next(request)


app.include_router(auth.router)
app.include_router(workspaces.router)
app.include_router(datasets.router)
app.include_router(analytics.router)
app.include_router(ml.router)
app.include_router(assistant.router)
app.include_router(reports.router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME, "env": settings.APP_ENV}
