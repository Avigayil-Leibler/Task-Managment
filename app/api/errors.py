from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.service.exceptions import (
    AuthenticationError,
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceError,
)

# Business errors raised by the Service layer and the HTTP status each one becomes.
STATUS_BY_ERROR = (
    (AuthenticationError, 401),
    (ForbiddenError, 403),
    (NotFoundError, 404),
    (ConflictError, 409),
    (BusinessRuleError, 400),
)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ServiceError)
    async def handle_service_error(request: Request, error: ServiceError):
        # an error type that is not listed is a programming mistake: answer 500
        status = next(
            (code for kind, code in STATUS_BY_ERROR if isinstance(error, kind)), 500
        )
        # same body shape as FastAPI's own errors: {"detail": "..."}
        return JSONResponse(status_code=status, content={"detail": error.message})
