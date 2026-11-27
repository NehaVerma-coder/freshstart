"""FastAPI entrypoint. Every response uses the envelope {success, data, error}."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import MAX_REQUEST_BYTES, get_settings
from app.db import get_conn, init_db

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def ok(data: Any = None) -> dict[str, Any]:
    """Build a success response envelope."""
    return {"success": True, "data": data, "error": None}


def fail(msg: str) -> dict[str, Any]:
    """Build an error response envelope."""
    return {"success": False, "data": None, "error": msg}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(title="FreshStart API", version="0.1.0", lifespan=lifespan)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_methods=["GET", "POST"],
        allow_headers=["content-type"],
    )

    @application.middleware("http")
    async def enforce_size_and_security_headers(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_REQUEST_BYTES:
                    return JSONResponse(status_code=413, content=fail("request body exceeds 5 MB"))
            except ValueError:
                return JSONResponse(status_code=400, content=fail("invalid content-length header"))

        body = await request.body()
        if len(body) > MAX_REQUEST_BYTES:
            return JSONResponse(status_code=413, content=fail("request body exceeds 5 MB"))

        response = await call_next(request)
        for header_name, header_val in SECURITY_HEADERS.items():
            response.headers.setdefault(header_name, header_val)
        return response

    @application.exception_handler(RequestValidationError)
    async def on_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", ()) if p != "body")
        msg = f"invalid request: {where}: {first.get('msg', 'validation error')}".strip()
        return JSONResponse(status_code=422, content=fail(msg))

    @application.exception_handler(StarletteHTTPException)
    async def on_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=fail(str(exc.detail)))

    @application.get("/health")
    def health() -> dict[str, Any]:
        init_db()
        with get_conn() as conn:
            conn.execute("SELECT 1").fetchone()
        return ok(
            {
                "status": "up",
                "mailbox": settings.mailbox,
                "mode": settings.mode,
            }
        )

    return application


app = create_app()
