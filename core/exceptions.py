"""Domain-level exceptions (messages are user-facing Arabic)."""


class DomainError(Exception):
    """Base class for all expected business-rule failures."""


class PermissionDenied(DomainError):
    pass


class AccountError(DomainError):
    pass


class WorkflowError(DomainError):
    pass


class ValidationError(DomainError):
    pass
