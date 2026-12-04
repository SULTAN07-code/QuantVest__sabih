from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["system"])

class HealthResponse(BaseModel):
    status: str
    service: str
    stage: str
    database: str

@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    # This endpoint reports process health only; it does not claim DB connectivity.
    return HealthResponse(
        status="ok",
        service="quantvest-psx-api",
        stage="foundation-scaffold",
        database="not_checked",
    )
