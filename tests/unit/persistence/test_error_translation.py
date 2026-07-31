"""Database failures are translated without leaking driver exceptions."""

from enterprise_knowledge_application import (
    DatabaseUnavailableError,
    RepositoryConflictError,
    RepositoryConstraintError,
)
from enterprise_knowledge_persistence.errors import translate_database_error
from sqlalchemy.exc import IntegrityError, OperationalError


class DriverFailure(Exception):
    def __init__(self, sqlstate: str) -> None:
        self.sqlstate = sqlstate


def test_unique_violation_is_conflict() -> None:
    error = IntegrityError("statement", {}, DriverFailure("23505"))
    assert isinstance(translate_database_error(error), RepositoryConflictError)


def test_foreign_key_violation_is_constraint_error() -> None:
    error = IntegrityError("statement", {}, DriverFailure("23503"))
    assert isinstance(translate_database_error(error), RepositoryConstraintError)


def test_operational_failure_is_unavailable() -> None:
    error = OperationalError("statement", {}, DriverFailure("08006"))
    assert isinstance(translate_database_error(error), DatabaseUnavailableError)
