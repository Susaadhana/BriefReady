"""Database persistence for projects and their analyses (all queries go through the ORM)."""
from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.project import utcnow
from app.models import Analysis, ConflictRecord, Project, QuestionRecord, RequirementRecord
from app.schemas.response import (
    ClientQuestion,
    Conflict,
    ProjectAnalysis,
    ProjectDetail,
    ProjectSummary,
    Requirement,
)


def _analysis_record(analysis: ProjectAnalysis, ai_model: Optional[str]) -> Analysis:
    record = Analysis(
        project_name=analysis.projectName,
        original_request=analysis.originalRequest,
        missing_fields=list(analysis.missingFields),
        is_demo=bool(analysis.isDemo),
        ai_model=ai_model,
    )
    record.requirements = [
        RequirementRecord(position=i, client_id=r.id, title=r.title, description=r.description,
                          status=r.status, evidence=r.evidence, category=r.category)
        for i, r in enumerate(analysis.requirements)
    ]
    record.conflicts = [
        ConflictRecord(position=i, client_id=c.id, title=c.title, statement1=c.statement1,
                       statement2=c.statement2, explanation=c.explanation)
        for i, c in enumerate(analysis.conflicts)
    ]
    record.questions = [
        QuestionRecord(position=i, client_id=q.id, question=q.question, priority=q.priority)
        for i, q in enumerate(analysis.questions)
    ]
    return record


def to_project_analysis(record: Analysis) -> ProjectAnalysis:
    return ProjectAnalysis(
        projectName=record.project_name,
        originalRequest=record.original_request,
        requirements=[Requirement(id=r.client_id, title=r.title, description=r.description,
                                  status=r.status, evidence=r.evidence, category=r.category)
                      for r in record.requirements],
        conflicts=[Conflict(id=c.client_id, title=c.title, statement1=c.statement1,
                            statement2=c.statement2, explanation=c.explanation) for c in record.conflicts],
        missingFields=list(record.missing_fields or []),
        questions=[ClientQuestion(id=q.client_id, question=q.question, priority=q.priority)
                   for q in record.questions],
        isDemo=True if record.is_demo else None,
    )


def create_project(db: Session, analysis: ProjectAnalysis, name: Optional[str] = None,
                   ai_model: Optional[str] = None) -> Project:
    project = Project(name=name or analysis.projectName, original_request=analysis.originalRequest)
    project.analyses.append(_analysis_record(analysis, ai_model))
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def get_project(db: Session, project_id: int) -> Optional[Project]:
    stmt = (
        select(Project)
        .where(Project.id == project_id)
        .options(selectinload(Project.analyses).selectinload(Analysis.requirements),
                 selectinload(Project.analyses).selectinload(Analysis.conflicts),
                 selectinload(Project.analyses).selectinload(Analysis.questions))
    )
    return db.execute(stmt).scalar_one_or_none()


def list_projects(db: Session, limit: int, offset: int) -> list[ProjectSummary]:
    projects = db.execute(
        select(Project).order_by(Project.updated_at.desc(), Project.id.desc()).limit(limit).offset(offset)
    ).scalars().all()
    if not projects:
        return []
    ids = [p.id for p in projects]
    latest_ids = dict(db.execute(
        select(Analysis.project_id, func.max(Analysis.id)).where(Analysis.project_id.in_(ids))
        .group_by(Analysis.project_id)
    ).all())

    def counts(model) -> dict[int, int]:
        if not latest_ids:
            return {}
        rows = db.execute(
            select(model.analysis_id, func.count(model.id))
            .where(model.analysis_id.in_(list(latest_ids.values())))
            .group_by(model.analysis_id)
        ).all()
        return dict(rows)

    req_c, con_c, q_c = counts(RequirementRecord), counts(ConflictRecord), counts(QuestionRecord)
    out = []
    for p in projects:
        aid = latest_ids.get(p.id)
        out.append(ProjectSummary(
            id=p.id, name=p.name, originalRequest=p.original_request, createdAt=p.created_at,
            updatedAt=p.updated_at, requirementCount=req_c.get(aid, 0), conflictCount=con_c.get(aid, 0),
            questionCount=q_c.get(aid, 0),
        ))
    return out


def update_project(db: Session, project: Project, name: Optional[str],
                   analysis: Optional[ProjectAnalysis]) -> Project:
    if name is not None:
        project.name = name
    if analysis is not None:
        project.original_request = analysis.originalRequest
        project.analyses.insert(0, _analysis_record(analysis, ai_model=None))
    project.updated_at = utcnow()
    db.commit()
    db.expire_all()
    return get_project(db, project.id)  # reload with fresh ordering


def delete_project(db: Session, project: Project) -> None:
    db.delete(project)
    db.commit()


def to_detail(project: Project) -> ProjectDetail:
    latest = project.latest_analysis
    return ProjectDetail(
        id=project.id, name=project.name, originalRequest=project.original_request,
        createdAt=project.created_at, updatedAt=project.updated_at,
        analysis=to_project_analysis(latest) if latest else None,
    )
