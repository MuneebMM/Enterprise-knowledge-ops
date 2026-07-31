"""Application-facing persistence ports."""

from enterprise_knowledge_application.exceptions import (
    DatabaseUnavailableError,
    EntityNotFoundError,
    InvalidRepositoryOperationError,
    PersistenceMappingError,
    RepositoryConflictError,
    RepositoryConstraintError,
    RepositoryError,
)
from enterprise_knowledge_application.unit_of_work import UnitOfWork

__all__ = [
    "DatabaseUnavailableError",
    "EntityNotFoundError",
    "InvalidRepositoryOperationError",
    "PersistenceMappingError",
    "RepositoryConflictError",
    "RepositoryConstraintError",
    "RepositoryError",
    "UnitOfWork",
]
