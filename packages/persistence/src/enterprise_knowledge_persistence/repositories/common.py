"""Narrow repository execution helpers; no generic CRUD behavior."""

from enterprise_knowledge_application.exceptions import InvalidRepositoryOperationError
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.errors import database_operation


def validate_page(limit: int, offset: int) -> None:
    if isinstance(limit, bool) or limit < 1 or limit > 100:
        raise InvalidRepositoryOperationError("limit must be between 1 and 100")
    if isinstance(offset, bool) or offset < 0:
        raise InvalidRepositoryOperationError("offset cannot be negative")


async def flush(session: AsyncSession) -> None:
    await database_operation(session.flush)
