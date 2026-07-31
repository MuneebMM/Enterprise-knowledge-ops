"""Narrow helpers for deterministic persistence mappings."""

from collections.abc import Callable
from typing import ParamSpec, TypeVar

from enterprise_knowledge_application.exceptions import PersistenceMappingError
from enterprise_knowledge_domain import DomainError

P = ParamSpec("P")
T = TypeVar("T")


def mapped(entity_name: str) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Translate domain reconstruction failures without doing generic conversion."""

    def decorate(function: Callable[P, T]) -> Callable[P, T]:
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                return function(*args, **kwargs)
            except PersistenceMappingError:
                raise
            except (DomainError, TypeError, ValueError, KeyError) as error:
                raise PersistenceMappingError(f"Could not map {entity_name}") from error

        return wrapped

    return decorate


def require_max_length(value: str, maximum: int, field_name: str) -> str:
    if len(value) > maximum:
        raise PersistenceMappingError(f"{field_name} exceeds persistence limit {maximum}")
    return value
