from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.response import ErrorResponse, ProjectAnalysis
from app.services import project_service
from app.services.pdf_service import generate_brief_pdf
from app.utils.security import export_rate_limit
from app.utils.validators import safe_filename

router = APIRouter(prefix="/api/export", tags=["export"], dependencies=[Depends(export_rate_limit)])

_PDF = {200: {"content": {"application/pdf": {}}, "description": "PDF project brief"}}


def _pdf_response(analysis: ProjectAnalysis) -> Response:
    pdf = generate_brief_pdf(analysis)
    filename = f"{safe_filename(analysis.projectName)}-brief.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"},
    )


@router.post("/pdf", response_class=Response, responses=_PDF)
def export_pdf(analysis: ProjectAnalysis) -> Response:
    """Body: a ProjectAnalysis object (exactly what /api/analyze returned, edits included)."""
    return _pdf_response(analysis)


@router.get("/pdf/{project_id}", response_class=Response,
            responses={**_PDF, 404: {"model": ErrorResponse, "description": "Project not found"}})
def export_saved_project_pdf(project_id: int = Path(ge=1), db: Session = Depends(get_db)) -> Response:
    project = project_service.get_project(db, project_id)
    if project is None or project.latest_analysis is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    return _pdf_response(project_service.to_project_analysis(project.latest_analysis))
