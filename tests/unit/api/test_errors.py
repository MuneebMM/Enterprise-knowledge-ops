"""Central error response behavior."""

from unittest.mock import Mock

import pytest
from enterprise_knowledge_api.correlation import REQUEST_ID_HEADER
from enterprise_knowledge_api.errors import ApplicationError
from enterprise_knowledge_api.main import create_app
from enterprise_knowledge_api.settings import Settings
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


async def test_application_error_has_stable_correlated_shape(settings: Settings) -> None:
    app = create_app(settings)

    @app.get("/_test/application-error")
    async def raise_application_error() -> None:
        raise ApplicationError(
            code="document_missing", message="Document not found.", status_code=404
        )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/_test/application-error", headers={REQUEST_ID_HEADER: "request-123"}
        )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "document_missing",
            "message": "Document not found.",
            "request_id": "request-123",
        }
    }
    assert response.headers[REQUEST_ID_HEADER] == "request-123"


async def test_unexpected_error_is_sanitized_and_correlated(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    app: FastAPI = create_app(settings)
    log_exception = Mock()
    monkeypatch.setattr("enterprise_knowledge_api.errors.logger.exception", log_exception)

    @app.get("/_test/unexpected-error")
    async def raise_unexpected_error() -> None:
        raise RuntimeError("sensitive implementation detail")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/_test/unexpected-error", headers={REQUEST_ID_HEADER: "request-456"}
        )

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "internal_error",
            "message": "An unexpected error occurred.",
            "request_id": "request-456",
        }
    }
    assert response.headers[REQUEST_ID_HEADER] == "request-456"
    assert "sensitive" not in response.text
    log_exception.assert_called_once()
    assert log_exception.call_args.kwargs["extra"] == {"request_id": "request-456"}


async def test_validation_error_has_stable_correlated_shape(settings: Settings) -> None:
    app = create_app(settings)

    @app.get("/_test/validation-error")
    async def require_integer(limit: int) -> None:
        del limit

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/_test/validation-error?limit=invalid",
            headers={REQUEST_ID_HEADER: "request-789"},
        )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "request_validation_error",
            "message": "The request is invalid.",
            "request_id": "request-789",
        }
    }
    assert response.headers[REQUEST_ID_HEADER] == "request-789"
