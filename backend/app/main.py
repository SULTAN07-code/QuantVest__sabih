from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.core import router as core_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="PSX portfolio research API. No bundled market-data feed or broker execution.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(health_router, prefix="/api/v1")
app.include_router(core_router, prefix="/api/v1")
