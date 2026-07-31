"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from enterprise_knowledge_api.correlation import correlation_middleware
from enterprise_knowledge_api.errors import register_error_handlers
from enterprise_knowledge_api.logging import configure_logging
from enterprise_knowledge_api.routes.health import router as health_router
from enterprise_knowledge_api.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an independently configured API application."""
    application_settings = settings or Settings.model_validate({})
    configure_logging(application_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.ready = True
        try:
            yield
        finally:
            app.state.ready = False

    app = FastAPI(
        title="Enterprise Knowledge Operations API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.ready = False
    app.middleware("http")(correlation_middleware)
    register_error_handlers(app)
    app.include_router(health_router)
    return app
