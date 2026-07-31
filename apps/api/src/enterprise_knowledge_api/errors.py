"""Centralized API error handling."""

import logging
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.requests import Request

from enterprise_knowledge_api.correlation import REQUEST_ID_HEADER

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ApplicationError(Exception):
    """Expected error safe to expose to an API client."""

    code: str
    message: str
    status_code: int = 400


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "unknown"))


def _response(request: Request, *, status_code: int, code: str, message: str) -> JSONResponse:
    request_id = _request_id(request)
    content: dict[str, Any] = {
        "error": {"code": code, "message": message, "request_id": request_id}
    }
    return JSONResponse(
        status_code=status_code,
        content=content,
        headers={REQUEST_ID_HEADER: request_id},
    )


async def application_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Render an expected application error."""
    if not isinstance(exc, ApplicationError):
        raise TypeError("application_error_handler received an unexpected exception type")
    logger.info("application_error", extra={"error_code": exc.code})
    return _response(request, status_code=exc.status_code, code=exc.code, message=exc.message)


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Render request validation failures without exposing implementation details."""
    if not isinstance(exc, RequestValidationError):
        raise TypeError("validation_error_handler received an unexpected exception type")
    logger.info("request_validation_error", extra={"validation_error_count": len(exc.errors())})
    return _response(
        request,
        status_code=422,
        code="request_validation_error",
        message="The request is invalid.",
    )


async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log unexpected failures and return a stable, sanitized response."""
    logger.exception(
        "unexpected_error",
        exc_info=exc,
        extra={"request_id": _request_id(request)},
    )
    return _response(
        request,
        status_code=500,
        code="internal_error",
        message="An unexpected error occurred.",
    )


def register_error_handlers(app: FastAPI) -> None:
    """Register all process-wide exception mappings."""
    app.add_exception_handler(ApplicationError, application_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
