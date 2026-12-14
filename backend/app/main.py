"""BriefReady backend – FastAPI application entry point.

Run with:  uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database import DATABASE_KIND, init_db
from app.routes import analysis, export, projects
from app.services.ai_service import AIServiceError
from app.utils.security import BodySizeLimitMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("briefready")

_HTTP_CODES = {400: "bad_request", 404: "not_found", 405: "method_not_allowed", 413: "payload_too_large",
               422: "validation_error", 429: "rate_limited"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    try:
        init_db()
        logger.info("Database ready (%s)", DATABASE_KIND)
    except Exception as exc:  # noqa: BLE001 - start anyway; /api/health reports the problem
        logger.error("Database initialisation failed (%s). Check DATABASE_URL (leave it empty to use the built-in SQLite file).",
                     exc.__class__.__name__)
    if not settings.ai_configured:
        logger.warning("AI provider not configured; missing: %s", ", ".join(settings.missing_ai_settings))
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BriefReady API",
        version=analysis.VERSION,
        description="AI-powered project requirement analysis and clarification.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
        expose_headers=["X-Project-Id", "X-Save-Error", "Content-Disposition", "Retry-After"],
        max_age=600,
    )
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes)

    @app.exception_handler(AIServiceError)
    async def _ai_error(_: Request, exc: AIServiceError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        errors = []
        for err in exc.errors():
            loc = ".".join(str(p) for p in err.get("loc", ()) if p != "body")
            msg = str(err.get("msg", "Invalid value")).removeprefix("Value error, ")
            errors.append({"field": loc or "body", "message": msg})
        summary = "; ".join(f"{e['field']}: {e['message']}" for e in errors[:3]) or "Invalid request."
        return JSONResponse(status_code=422, content={"detail": summary, "code": "validation_error", "errors": errors})

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc.detail), "code": _HTTP_CODES.get(exc.status_code, "http_error")},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(SQLAlchemyError)
    async def _db_error(_: Request, exc: SQLAlchemyError):
        logger.error("Database error: %s", exc.__class__.__name__)
        return JSONResponse(status_code=503, content={
            "detail": "The database is unavailable. Check DATABASE_URL in backend/.env (leave it empty to use the built-in SQLite file).",
            "code": "database_unavailable"})

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception):
        logger.exception("Unhandled error")
        return JSONResponse(status_code=500, content={"detail": "Internal server error.", "code": "internal_error"})

    app.include_router(analysis.router)
    app.include_router(projects.router)
    app.include_router(export.router)

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": "BriefReady API", "docs": "/docs", "health": "/api/health"}

    return app


app = create_app()
