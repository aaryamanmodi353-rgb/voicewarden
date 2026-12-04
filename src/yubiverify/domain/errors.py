"""Typed application errors."""


class DomainError(Exception):
    """Base class for expected domain failures."""

    status_code = 400
    code = "domain_error"


class PolicyError(DomainError):
    """Invalid or unsupported policy configuration."""

    code = "invalid_policy"


class DuplicateEventError(DomainError):
    """Same call sequence was submitted with different content."""

    code = "duplicate_event_conflict"


class QueueFullError(DomainError):
    """A bounded processing queue has no capacity."""

    status_code = 429
    code = "queue_full"


class NotFoundError(DomainError):
    """Requested persisted entity does not exist."""

    status_code = 404
    code = "not_found"


class EvaluationError(DomainError):
    """Evaluation cannot safely produce a clean verdict."""

    code = "evaluation_failed"
