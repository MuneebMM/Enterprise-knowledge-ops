"""Shared test fixtures."""

from collections.abc import AsyncIterator

import pytest
from enterprise_knowledge_api.main import create_app
from enterprise_knowledge_api.settings import Environment, Settings
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def settings() -> Settings:
    """Return isolated settings without reading developer environment values."""
    return Settings(environment=Environment.TEST)


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[AsyncClient]:
    """Provide an asynchronous in-process API client."""
    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as test_client:
            yield test_client
