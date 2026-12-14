from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import check_db_connection, get_db
from app.schemas.request import AnalyzeRequest
from app.schemas.response import ErrorResponse, HealthResponse, ProjectAnalysis
from app.services.ai_service import AIClient, get_ai_client
from app.services.analysis_service import analyse_request
from app.services.project_service import create_project
from app.utils.security import analyze_rate_limit

logger = logging.getLogger("briefready.routes.analysis")
router = APIRouter(prefix="/api", tags=["analysis"])

VERSION = "1.0.0"


@router.get("/health", response_model=HealthResponse, response_model_exclude_none=True)
def health() -> HealthResponse:
    settings = get_settings()
    db_ok = check_db_connection()
    return HealthResponse(
        status="ok" if db_ok and settings.ai_configured else "degraded",
        database="connected" if db_ok else "disconnected",
        aiConfigured=settings.ai_configured,
        aiModel=settings.ai_model or None,
        version=VERSION,
    )


@router.post(
    "/analyze",
    response_model=ProjectAnalysis,
    response_model_exclude_none=True,
    dependencies=[Depends(analyze_rate_limit)],
    responses={
        422: {"model": ErrorResponse, "description": "Invalid or empty request"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        502: {"model": ErrorResponse, "description": "AI provider error or invalid AI output"},
        503: {"model": ErrorResponse, "description": "AI provider not configured"},
        504: {"model": ErrorResponse, "description": "AI provider timed out"},
    },
)
def analyze(
    body: AnalyzeRequest,
    response: Response,
    ai: AIClient = Depends(get_ai_client),
    db: Session = Depends(get_db),
) -> ProjectAnalysis:
    """Analyse a vague project request with AI and return a ProjectAnalysis (frontend format).

    When AUTO_SAVE_ANALYSES is on, the result is also stored and its id returned in the
    `X-Project-Id` response header. A database problem never hides a successful analysis.
    """
    analysis = analyse_request(body.request, ai)

    if get_settings().auto_save_analyses:
        try:
            project = create_project(db, analysis, ai_model=ai.model)
            response.headers["X-Project-Id"] = str(project.id)
        except SQLAlchemyError as exc:
            db.rollback()
            logger.error("Analysis succeeded but could not be saved: %s", exc.__class__.__name__)
            response.headers["X-Save-Error"] = "database-unavailable"
    return analysis
