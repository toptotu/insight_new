from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.db import AsyncSessionLocal
from app.feedback.review.service import ReviewService

router = APIRouter(prefix="/review", tags=["review"])


def get_review_service() -> ReviewService:
    return ReviewService(session_factory=AsyncSessionLocal)


class CreateReviewTask(BaseModel):
    finding_id: str
    audit_id: str
    reason: str = ""
    priority: str = "medium"


class AnnotationPayload(BaseModel):
    verdict: str
    corrected_severity: Optional[str] = None
    corrected_description: Optional[str] = None
    fix_recommendation: Optional[str] = None
    rule_feedback: Optional[dict] = None
    reviewer_id: str = "anonymous"


@router.get("/tasks")
async def list_tasks(status: Optional[str] = None, skip: int = 0, limit: int = 50):
    svc = get_review_service()
    return await svc.list_tasks(status=status, skip=skip, limit=limit)


@router.post("/tasks")
async def create_task(payload: CreateReviewTask):
    svc = get_review_service()
    task_id = await svc.create_review_task(
        finding_id=payload.finding_id,
        audit_id=payload.audit_id,
        reason=payload.reason,
        priority=payload.priority,
    )
    return {"task_id": task_id, "message": "Review task created"}


@router.post("/tasks/{task_id}/annotate")
async def annotate(task_id: str, payload: AnnotationPayload):
    svc = get_review_service()
    try:
        ann_id = await svc.submit_annotation(
            task_id=task_id,
            annotation=payload.model_dump(exclude={"reviewer_id"}),
            reviewer_id=payload.reviewer_id,
        )
        return {"annotation_id": ann_id, "message": "Annotation submitted successfully"}
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/stats")
async def get_stats():
    svc = get_review_service()
    return await svc.get_stats()
