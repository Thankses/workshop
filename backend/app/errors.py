from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.responses import Response

from app.logging import configure_logging

logger_name = "thankses.api"


def error_body(
    code: str,
    message: str,
    request_id: str,
    fields: dict[str, str] | None = None,
) -> dict[str, object]:
    return {
        "error": {
            "code": code,
            "message": message,
            "fields": fields or {},
            "request_id": request_id,
        }
    }


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_body(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        fields: dict[str, str] = {}
        for err in exc.errors():
            loc = [str(part) for part in err.get("loc", []) if part not in {"body", "query"}]
            if loc:
                fields[".".join(loc)] = "Check this field"
        return JSONResponse(
            status_code=422,
            content=error_body("invalid", "Check the highlighted fields", request_id, fields),
        )

    @app.exception_handler(HTTPException)
    async def http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        detail = exc.detail
        fields: dict[str, str] = {}
        message = "Request failed"
        code = "http_error"
        if isinstance(detail, str):
            message = detail
        elif isinstance(detail, dict):
            raw_fields = detail.get("fields", {})
            message = str(detail.get("message", message))
            code = str(detail.get("code", code))
            if isinstance(raw_fields, dict):
                fields = {str(key): str(value) for key, value in raw_fields.items()}
        if exc.status_code == 404:
            code = "not_found"
        elif exc.status_code == 503:
            code = "not_ready"
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(code, message, request_id, fields),
        )

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        import logging

        request_id = getattr(request.state, "request_id", "")
        logging.getLogger(logger_name).exception(
            "unhandled error",
            extra={"request_id": request_id, "error_type": type(exc).__name__},
        )
        return JSONResponse(
            status_code=500,
            content=error_body("internal_error", "Something went wrong", request_id),
        )


def request_id_middleware(
    app: FastAPI,
) -> Callable[[Request, Callable[[Request], Awaitable[Response]]], Awaitable[Response]]:
    configure_logging()

    @app.middleware("http")
    async def attach_request_id(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        import uuid

        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response

    return attach_request_id
