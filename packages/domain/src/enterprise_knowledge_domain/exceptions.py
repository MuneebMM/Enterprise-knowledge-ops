"""Exceptions raised by domain invariants and lifecycle operations."""


class DomainError(Exception):
    """Base class for errors produced by the domain model."""


class InvariantViolation(DomainError, ValueError):
    """A domain object could not be constructed with the supplied values."""


class InvalidStateTransition(DomainError):
    """An entity cannot perform the requested lifecycle transition."""
