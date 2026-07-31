"""Process health endpoints."""

from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

router = APIRouter(prefix="/health", tags=["health"])


class LiveResponse(BaseModel):
    """Liveness response body."""

    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    """Readiness response body."""

    status: Literal["ready", "not_ready"]


@router.get("/live", response_model=LiveResponse)
async def live() -> LiveResponse:
    """Report that the API process can serve requests."""
    return LiveResponse()


@router.get("/ready", response_model=ReadyResponse)
async def ready(request: Request, response: Response) -> ReadyResponse:
    """Report that configuration and application initialization succeeded."""
    if not request.app.state.ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadyResponse(status="not_ready")
    return ReadyResponse(status="ready")
