import logging
import time
import uuid

from fastapi import FastAPI, Request

logger = logging.getLogger("app.requests")


def register_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        # a short id that ties the log line to the response the client received
        request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # an error nobody handled: log it with the traceback, then let it continue
            _log(request, request_id, 500, started, logging.ERROR, exc_info=True)
            raise
        response.headers["X-Request-ID"] = request_id
        if response.status_code >= 500:
            level = logging.ERROR
        elif response.status_code >= 400:
            level = logging.WARNING
        else:
            level = logging.INFO
        _log(request, request_id, response.status_code, started, level)
        return response


def _log(request, request_id, status_code, started, level, exc_info=False):
    duration_ms = (time.perf_counter() - started) * 1000
    client = request.client.host if request.client else "-"
    # set by get_current_user when the request carried a valid login cookie
    user_id = getattr(request.state, "user_id", None)
    # Only the path is logged: never the query string, headers, cookies or the body,
    # which can contain passwords, the login token or personal text.
    logger.log(
        level,
        "id=%s %s %s -> %s %.1fms ip=%s user=%s",
        request_id,
        request.method,
        request.url.path,
        status_code,
        duration_ms,
        client,
        user_id if user_id is not None else "-",
        exc_info=exc_info,
    )
