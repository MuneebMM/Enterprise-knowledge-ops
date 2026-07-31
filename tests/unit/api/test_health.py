"""Health endpoint behavior."""

from uuid import UUID

from enterprise_knowledge_api.correlation import REQUEST_ID_HEADER
from enterprise_knowledge_api.main import create_app
from enterprise_knowledge_api.settings import Settings
from httpx import ASGITransport, AsyncClient


async def test_live_reports_ok_with_generated_request_id(client: AsyncClient) -> None:
    response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["content-type"] == "application/json"
    UUID(response.headers[REQUEST_ID_HEADER])


async def test_ready_reports_ready_and_preserves_safe_request_id(client: AsyncClient) -> None:
    request_id = "tenant-sync:01HV8Z"

    response = await client.get("/health/ready", headers={REQUEST_ID_HEADER: request_id})

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert response.headers[REQUEST_ID_HEADER] == request_id


async def test_unsafe_request_id_is_replaced(client: AsyncClient) -> None:
    response = await client.get("/health/live", headers={REQUEST_ID_HEADER: "unsafe value\n"})

    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] != "unsafe value\n"
    UUID(response.headers[REQUEST_ID_HEADER])


async def test_ready_rejects_traffic_outside_application_lifespan(settings: Settings) -> None:
    app = create_app(settings)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        before_startup = await test_client.get("/health/ready")

        async with app.router.lifespan_context(app):
            during_lifespan = await test_client.get("/health/ready")

        after_shutdown = await test_client.get("/health/ready")

    assert before_startup.status_code == 503
    assert before_startup.json() == {"status": "not_ready"}
    assert during_lifespan.status_code == 200
    assert during_lifespan.json() == {"status": "ready"}
    assert after_shutdown.status_code == 503
    assert after_shutdown.json() == {"status": "not_ready"}
