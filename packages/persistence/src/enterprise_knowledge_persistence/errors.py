"""Translate database implementation errors at the adapter boundary."""

from collections.abc import Awaitable, Callable

from enterprise_knowledge_application.exceptions import (
    DatabaseUnavailableError,
    RepositoryConflictError,
    RepositoryConstraintError,
    RepositoryError,
)
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError


def translate_database_error(error: DBAPIError) -> RepositoryError:
    """Return a stable error without exposing driver-specific details."""
    sqlstate = getattr(error.orig, "sqlstate", None)
    if isinstance(error, IntegrityError):
        if sqlstate == "23505":
            return RepositoryConflictError("A persisted value conflicts with existing data")
        return RepositoryConstraintError("A database constraint rejected the operation")
    if isinstance(error, OperationalError) or (
        isinstance(sqlstate, str) and sqlstate.startswith("08")
    ):
        return DatabaseUnavailableError("The database is unavailable")
    return DatabaseUnavailableError("The database operation failed")


async def database_operation[T](operation: Callable[[], Awaitable[T]]) -> T:
    try:
        return await operation()
    except DBAPIError as error:
        raise translate_database_error(error) from error
