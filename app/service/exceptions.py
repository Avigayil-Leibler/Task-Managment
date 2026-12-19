class ServiceError(Exception):
    """Base class for business errors. The API layer maps them to HTTP codes."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(ServiceError):
    """The requested resource does not exist (the API will return 404)."""


class ConflictError(ServiceError):
    """The action conflicts with existing data (the API will return 409)."""


class BusinessRuleError(ServiceError):
    """The request breaks a business rule (the API will return 400)."""


class AuthenticationError(ServiceError):
    """The caller is not logged in or the credentials are wrong (the API will return 401)."""


class ForbiddenError(ServiceError):
    """The user may not do this (the API will return 403)."""