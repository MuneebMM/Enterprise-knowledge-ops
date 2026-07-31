"""Stable errors exposed by application-facing persistence ports."""


class RepositoryError(Exception):
    """Base error for repository and unit-of-work failures."""


class EntityNotFoundError(RepositoryError):
    """A required tenant-scoped entity no longer exists."""


class RepositoryConflictError(RepositoryError):
    """A uniqueness or optimistic-concurrency conflict occurred."""


class RepositoryConstraintError(RepositoryError):
    """A database relationship or check constraint was rejected."""


class PersistenceMappingError(RepositoryError):
    """Persistence data could not be mapped to or from a domain object."""


class DatabaseUnavailableError(RepositoryError):
    """The configured database could not complete an operation."""


class InvalidRepositoryOperationError(RepositoryError):
    """A repository operation violated its explicit usage contract."""
