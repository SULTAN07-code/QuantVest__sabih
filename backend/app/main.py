from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.core import router as core_router, Base, engine
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment == "development":
        Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title=settings.app_name, version="0.2.0",
    description="PSX portfolio research API; no broker execution or bundled market-data feed.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=False,
    allow_methods=["GET","POST"], allow_headers=["Content-Type"])
app.include_router(health_router,prefix="/api/v1")
app.include_router(core_router,prefix="/api/v1")
