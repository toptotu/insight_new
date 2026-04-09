import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy import select, update
from app.models.db.models import ReviewTaskDB, ReviewAnnotationDB, FindingDB

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, session_factory):
        self._session = session_factory

    async def create_review_task(
        self, finding_id: str, audit_id: str, reason: str = "", priority: str = "medium"
    ) -> str:
        async with self._session() as session:
            task = ReviewTaskDB(
                finding_id=finding_id,
                audit_id=audit_id,
                trigger_reason=reason,
                priority=priority,
            )
            session.add(task)
            await session.commit()
            await session.refresh(task)
            return str(task.id)

    async def list_tasks(
        self, status: Optional[str] = None, skip: int = 0, limit: int = 50
    ) -> List[Dict[str, Any]]:
        async with self._session() as session:
            q = select(ReviewTaskDB)
            if status:
                q = q.where(ReviewTaskDB.status == status)
            q = q.order_by(ReviewTaskDB.created_at.desc()).offset(skip).limit(limit)
            result = await session.execute(q)
            tasks = result.scalars().all()
            out = []
            for t in tasks:
                finding = None
                if t.finding_id:
                    fr = await session.execute(select(FindingDB).where(FindingDB.id == t.finding_id))
                    finding = fr.scalar_one_or_none()
                out.append({
                    "id": str(t.id),
                    "finding_id": t.finding_id,
                    "audit_id": t.audit_id,
                    "status": t.status,
                    "priority": t.priority,
                    "trigger_reason": t.trigger_reason,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    "finding": {
                        "title": finding.title if finding else "",
                        "severity": finding.severity if finding else "",
                        "category": finding.category if finding else "",
                        "description": finding.description if finding else "",
                        "location": finding.location if finding else {},
                    } if finding else None,
                })
            return out

    async def submit_annotation(
        self, task_id: str, annotation: Dict[str, Any], reviewer_id: str = "anonymous"
    ) -> str:
        async with self._session() as session:
            task_result = await session.execute(
                select(ReviewTaskDB).where(ReviewTaskDB.id == task_id)
            )
            task = task_result.scalar_one_or_none()
            if not task:
                raise ValueError(f"Review task {task_id} not found")

            ann = ReviewAnnotationDB(
                review_task_id=task_id,
                finding_id=task.finding_id,
                reviewer_id=reviewer_id,
                verdict=annotation["verdict"],
                corrected_severity=annotation.get("corrected_severity"),
                corrected_description=annotation.get("corrected_description"),
                fix_recommendation=annotation.get("fix_recommendation"),
                rule_feedback=annotation.get("rule_feedback"),
            )
            session.add(ann)
            task.status = "completed"
            task.completed_at = datetime.utcnow()

            if task.finding_id and annotation.get("verdict") in ("true_positive", "false_positive"):
                new_status = "confirmed" if annotation["verdict"] == "true_positive" else "false_positive"
                await session.execute(
                    update(FindingDB)
                    .where(FindingDB.id == task.finding_id)
                    .values(validation_status=new_status)
                )

            await session.commit()
            await session.refresh(ann)
            return str(ann.id)

    async def get_stats(self) -> Dict[str, Any]:
        async with self._session() as session:
            all_result = await session.execute(select(ReviewTaskDB))
            all_tasks = all_result.scalars().all()
            pending = sum(1 for t in all_tasks if t.status == "pending")
            completed = sum(1 for t in all_tasks if t.status == "completed")
            return {
                "total": len(all_tasks),
                "pending": pending,
                "completed": completed,
                "completion_rate": round(completed / max(1, len(all_tasks)), 3),
            }
