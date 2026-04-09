import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db.models import AuditTaskDB, FindingDB
from app.models.domain.audit import AuditRequest, AuditTask, AuditReport, TaskStatus, ScannerType, ProjectType
from app.services.progress_service import progress_service

logger = logging.getLogger(__name__)

_running_tasks: Dict[str, asyncio.Task] = {}


async def submit_audit(request: AuditRequest, db: AsyncSession, knowledge_base=None) -> AuditTaskDB:
    db_task = AuditTaskDB(
        target_path=request.target_path or "",
        project_type=request.project_type.value if request.project_type else None,
        scan_depth=request.scan_depth.value,
        priority=request.priority.value,
        enabled_scanners=[s.value for s in (request.enabled_scanners or [])],
        config=request.config,
        status="queued",
    )
    db.add(db_task)
    await db.commit()
    await db.refresh(db_task)

    asyncio.create_task(
        _run_scan_bg(str(db_task.id), request, knowledge_base)
    )
    return db_task


async def _run_scan_bg(task_id: str, request: AuditRequest, knowledge_base=None):
    from app.db import AsyncSessionLocal
    from app.scanner.engine import build_engine

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(AuditTaskDB)
            .where(AuditTaskDB.id == task_id)
            .values(status="running", started_at=datetime.utcnow())
        )
        await session.commit()

    async def on_progress(event):
        await progress_service.broadcast(event)

    try:
        engine = build_engine(
            progress_callback=on_progress,
            knowledge_base=knowledge_base,
        )
        task = AuditTask(
            task_id=task_id,
            target_path=request.target_path or "",
            project_type=request.project_type,
            scan_depth=request.scan_depth,
            priority=request.priority,
            enabled_scanners=request.enabled_scanners or [],
            config=request.config,
        )
        report = await engine.run(task)
        await _save_report(task_id, report)
    except Exception as e:
        logger.error(f"Background scan failed for {task_id}: {e}", exc_info=True)
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(AuditTaskDB)
                .where(AuditTaskDB.id == task_id)
                .values(status="failed", error_message=str(e), completed_at=datetime.utcnow())
            )
            await session.commit()


async def _save_report(task_id: str, report: AuditReport):
    from app.db import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        for finding in report.findings:
            db_finding = FindingDB(
                id=finding.id,
                audit_id=task_id,
                title=finding.title,
                category=finding.category,
                severity=finding.severity.value,
                confidence=finding.confidence,
                location=finding.location.model_dump() if finding.location else {},
                description=finding.description,
                impact=finding.impact,
                recommendation=finding.recommendation,
                poc=finding.poc,
                sources=finding.sources,
                validation_status=finding.validation_status.value,
                filter_reason=finding.filter_reason,
                design_rationale=finding.design_rationale,
                rule_id=finding.rule_id,
                extra_metadata=finding.metadata,
            )
            session.add(db_finding)

        status = "completed" if report.status == "completed" else "failed"
        await session.execute(
            update(AuditTaskDB)
            .where(AuditTaskDB.id == task_id)
            .values(
                status=status,
                completed_at=datetime.utcnow(),
                scan_duration=report.scan_duration_seconds,
                error_message=report.error,
            )
        )
        await session.commit()
    logger.info(f"Saved report for {task_id}: {len(report.findings)} findings")
