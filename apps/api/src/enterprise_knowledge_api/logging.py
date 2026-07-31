"""Structured JSON logging configuration."""

import json
import logging
from datetime import UTC, datetime
from typing import Any, TextIO

from enterprise_knowledge_api.correlation import correlation_id
from enterprise_knowledge_api.settings import Settings

_STANDARD_LOG_RECORD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__)


class _ApplicationLogHandler(logging.StreamHandler[TextIO]):
    """A process handler owned by this application configuration."""


class JsonFormatter(logging.Formatter):
    """Serialize log records as one JSON object per line."""

    def __init__(self, *, service: str, environment: str) -> None:
        super().__init__()
        self._service = service
        self._environment = environment

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self._service,
            "environment": self._environment,
        }
        request_id = correlation_id.get()
        if request_id is not None:
            payload["request_id"] = request_id
        for key, value in record.__dict__.items():
            if key not in _STANDARD_LOG_RECORD_FIELDS and key not in payload:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging(settings: Settings) -> None:
    """Idempotently configure application-owned process logging."""
    handler = _ApplicationLogHandler()
    handler.setFormatter(
        JsonFormatter(service=settings.service_name, environment=settings.environment.value)
    )
    root_logger = logging.getLogger()
    root_logger.handlers = [
        existing
        for existing in root_logger.handlers
        if not isinstance(existing, _ApplicationLogHandler)
    ]
    root_logger.addHandler(handler)
    root_logger.setLevel(settings.log_level.value)
