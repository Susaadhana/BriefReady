from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.request import ProjectCreate, ProjectUpdate
from app.schemas.response import ErrorResponse, ProjectDetail, ProjectSummary
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["projects"])

_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Project not found"}}


def _get_or_404(db: Session, project_id: int):
    project = project_service.get_project(db, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    return project


@router.get("", response_model=list[ProjectSummary])
def list_projects(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[ProjectSummary]:
    return project_service.list_projects(db, limit=limit, offset=offset)


@router.get("/{project_id}", response_model=ProjectDetail, response_model_exclude_none=True, responses=_NOT_FOUND)
def get_project(project_id: int = Path(ge=1), db: Session = Depends(get_db)) -> ProjectDetail:
    return project_service.to_detail(_get_or_404(db, project_id))


@router.post("", response_model=ProjectDetail, response_model_exclude_none=True, status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)) -> ProjectDetail:
    project = project_service.create_project(db, body.analysis, name=body.name)
    return project_service.to_detail(project_service.get_project(db, project.id))


@router.put("/{project_id}", response_model=ProjectDetail, response_model_exclude_none=True, responses=_NOT_FOUND)
def update_project(body: ProjectUpdate, project_id: int = Path(ge=1), db: Session = Depends(get_db)) -> ProjectDetail:
    if body.name is None and body.analysis is None:
        raise HTTPException(status_code=422, detail="Provide 'name' and/or 'analysis' to update.")
    project = _get_or_404(db, project_id)
    project = project_service.update_project(db, project, body.name, body.analysis)
    return project_service.to_detail(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_NOT_FOUND)
def delete_project(project_id: int = Path(ge=1), db: Session = Depends(get_db)) -> Response:
    project_service.delete_project(db, _get_or_404(db, project_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
