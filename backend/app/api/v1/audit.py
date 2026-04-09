import os
import shutil
import tempfile
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from app.db import get_db
from app.models.db.models import AuditTaskDB, FindingDB
from app.models.domain.audit import AuditRequest, ProjectType, ScanDepth, Priority
from app.services.audit_service import submit_audit
from app.services.progress_service import progress_service

router = APIRouter(prefix="/audit", tags=["audit"])


class SubmitRequest(BaseModel):
    target_path: Optional[str] = None
    project_type: Optional[str] = None
    scan_depth: str = "standard"
    priority: str = "medium"
    enabled_scanners: Optional[List[str]] = None
    config: dict = {}


@router.post("/submit")
async def submit(
    req: SubmitRequest,
    db: AsyncSession = Depends(get_db),
):
    from app.dependencies import get_knowledge_base
    kb = await get_knowledge_base()

    target = req.target_path or ""
    if not target:
        raise HTTPException(400, "target_path is required")
    if not os.path.exists(target):
        raise HTTPException(400, f"Path does not exist: {target}")

    from app.models.domain.audit import ScannerType
    scanners = None
    if req.enabled_scanners:
        try:
            scanners = [ScannerType(s) for s in req.enabled_scanners]
        except ValueError as e:
            raise HTTPException(400, f"Invalid scanner type: {e}")

    audit_req = AuditRequest(
        target_path=target,
        project_type=ProjectType(req.project_type) if req.project_type else None,
        scan_depth=ScanDepth(req.scan_depth),
        priority=Priority(req.priority),
        enabled_scanners=scanners,
        config=req.config,
    )
    task = await submit_audit(audit_req, db, knowledge_base=kb)
    return {
        "audit_id": str(task.id),
        "status": task.status,
        "message": "Audit task submitted successfully",
    }


@router.post("/upload")
async def upload_and_submit(
    file: UploadFile = File(...),
    project_type: Optional[str] = Form(None),
    scan_depth: str = Form("standard"),
    db: AsyncSession = Depends(get_db),
):
    from app.dependencies import get_knowledge_base
    kb = await get_knowledge_base()

    suffix = os.path.splitext(file.filename or "code.txt")[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    audit_req = AuditRequest(
        target_path=tmp_path,
        project_type=ProjectType(project_type) if project_type else None,
        scan_depth=ScanDepth(scan_depth),
    )
    task = await submit_audit(audit_req, db, knowledge_base=kb)
    return {"audit_id": str(task.id), "status": task.status}


@router.get("/list")
async def list_tasks(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditTaskDB).order_by(desc(AuditTaskDB.created_at)).offset(skip).limit(limit)
    )
    tasks = result.scalars().all()
    return [
        {
            "id": str(t.id),
            "target_path": t.target_path,
            "project_type": t.project_type,
            "status": t.status,
            "priority": t.priority,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            "scan_duration": t.scan_duration,
        }
        for t in tasks
    ]


@router.get("/{audit_id}/status")
async def get_status(audit_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AuditTaskDB).where(AuditTaskDB.id == audit_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, f"Audit task {audit_id} not found")
    return {
        "audit_id": str(task.id),
        "status": task.status,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "scan_duration": task.scan_duration,
        "error": task.error_message,
    }


@router.get("/{audit_id}/report")
async def get_report(audit_id: str, db: AsyncSession = Depends(get_db)):
    task_result = await db.execute(select(AuditTaskDB).where(AuditTaskDB.id == audit_id))
    task = task_result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Audit not found")

    findings_result = await db.execute(
        select(FindingDB).where(FindingDB.audit_id == audit_id)
    )
    findings = findings_result.scalars().all()

    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    findings_out = []
    for f in findings:
        sev = f.severity or "informational"
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        findings_out.append({
            "id": str(f.id),
            "title": f.title,
            "category": f.category,
            "severity": f.severity,
            "confidence": f.confidence,
            "location": f.location,
            "description": f.description,
            "impact": f.impact,
            "recommendation": f.recommendation,
            "poc": f.poc,
            "sources": f.sources,
            "validation_status": f.validation_status,
        })

    return {
        "audit_id": str(task.id),
        "target": task.target_path,
        "project_type": task.project_type,
        "status": task.status,
        "scan_duration_seconds": task.scan_duration,
        "summary": {**severity_counts, "total_findings": len(findings)},
        "findings": findings_out,
    }


@router.websocket("/ws/{audit_id}/progress")
async def ws_progress(websocket: WebSocket, audit_id: str):
    await progress_service.connect(audit_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        progress_service.disconnect(audit_id, websocket)
