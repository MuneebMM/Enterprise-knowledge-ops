"""Structured process logging behavior."""

import json
import logging

from enterprise_knowledge_api.correlation import correlation_id
from enterprise_knowledge_api.logging import JsonFormatter, configure_logging
from enterprise_knowledge_api.settings import Settings


def test_json_formatter_emits_context_and_structured_fields() -> None:
    formatter = JsonFormatter(service="test-service", environment="test")
    record = logging.LogRecord(
        name="test.logger",
        level=logging.ERROR,
        pathname=__file__,
        lineno=12,
        msg="operation_failed",
        args=(),
        exc_info=None,
    )
    record.error_code = "document_missing"
    token = correlation_id.set("request-123")
    try:
        payload = json.loads(formatter.format(record))
    finally:
        correlation_id.reset(token)

    assert payload["message"] == "operation_failed"
    assert payload["level"] == "ERROR"
    assert payload["service"] == "test-service"
    assert payload["environment"] == "test"
    assert payload["request_id"] == "request-123"
    assert payload["error_code"] == "document_missing"


def test_logging_configuration_is_idempotent_and_preserves_foreign_handlers(
    settings: Settings,
) -> None:
    root_logger = logging.getLogger()
    foreign_handler = logging.NullHandler()
    original_handlers = root_logger.handlers[:]
    original_level = root_logger.level
    root_logger.handlers = [foreign_handler]
    try:
        configure_logging(settings)
        configure_logging(settings)

        assert foreign_handler in root_logger.handlers
        assert len(root_logger.handlers) == 2
    finally:
        root_logger.handlers = original_handlers
        root_logger.setLevel(original_level)
