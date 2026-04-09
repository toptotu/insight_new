import logging
from typing import List, Dict, Any, Optional
from sqlalchemy import select, insert
from app.models.db.models import VulnerabilityDB, ChecklistItemDB, FindingDB
from app.models.domain.audit import AuditReport, ValidationStatus

logger = logging.getLogger(__name__)


class KnowledgeBase:
    def __init__(self, session_factory):
        self._session = session_factory

    async def search_similar_vulnerabilities(
        self, code: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        try:
            keywords = self._extract_keywords(code)
            async with self._session() as session:
                result = await session.execute(
                    select(VulnerabilityDB).where(VulnerabilityDB.is_active == True).limit(top_k * 3)
                )
                vulns = result.scalars().all()
                scored = []
                for v in vulns:
                    score = sum(1 for kw in keywords if kw in (v.description or "").lower() or kw in (v.category or "").lower())
                    if score > 0:
                        scored.append((score, v))
                scored.sort(key=lambda x: -x[0])
                return [
                    {
                        "id": str(v.id),
                        "title": v.title,
                        "category": v.category,
                        "severity": v.severity,
                        "description": v.description,
                        "code_pattern": v.code_pattern,
                    }
                    for _, v in scored[:top_k]
                ]
        except Exception as e:
            logger.error(f"Knowledge base search error: {e}")
            return []

    def _extract_keywords(self, code: str) -> List[str]:
        import re
        words = re.findall(r'\b[a-zA-Z]{4,}\b', code.lower())
        stopwords = {"this", "that", "with", "from", "have", "function", "return", "const", "import"}
        return list(set(w for w in words if w not in stopwords))[:20]

    async def get_checklist(self, project_type: str) -> List[Dict[str, Any]]:
        try:
            async with self._session() as session:
                result = await session.execute(
                    select(ChecklistItemDB).where(
                        ChecklistItemDB.project_type.in_([project_type, "generic"]),
                        ChecklistItemDB.is_active == True,
                    )
                )
                items = result.scalars().all()
                return [
                    {
                        "id": str(item.id),
                        "category": item.category,
                        "item_name": item.item_name,
                        "description": item.description,
                        "severity": item.severity,
                    }
                    for item in items
                ]
        except Exception as e:
            logger.error(f"Checklist retrieval error: {e}")
            return []

    async def list_vulnerabilities(
        self, skip: int = 0, limit: int = 50, category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        async with self._session() as session:
            q = select(VulnerabilityDB).where(VulnerabilityDB.is_active == True)
            if category:
                q = q.where(VulnerabilityDB.category == category)
            q = q.offset(skip).limit(limit)
            result = await session.execute(q)
            vulns = result.scalars().all()
            return [
                {
                    "id": str(v.id),
                    "title": v.title,
                    "category": v.category,
                    "severity": v.severity,
                    "description": v.description,
                    "source": v.source,
                    "tags": v.tags,
                    "created_at": v.created_at.isoformat() if v.created_at else None,
                }
                for v in vulns
            ]

    async def add_vulnerability(self, data: Dict[str, Any]) -> str:
        async with self._session() as session:
            vuln = VulnerabilityDB(
                title=data["title"],
                category=data.get("category", "unknown"),
                severity=data.get("severity", "medium"),
                description=data.get("description", ""),
                code_pattern=data.get("code_pattern", ""),
                exploit_detail=data.get("exploit_detail", ""),
                fix_guidance=data.get("fix_guidance", ""),
                source=data.get("source", "manual"),
                tags=data.get("tags", []),
            )
            session.add(vuln)
            await session.commit()
            await session.refresh(vuln)
            return str(vuln.id)

    async def ingest_report(self, report: AuditReport):
        async with self._session() as session:
            for finding in report.findings:
                if finding.validation_status == ValidationStatus.CONFIRMED and finding.confidence > 0.7:
                    vuln = VulnerabilityDB(
                        title=finding.title,
                        category=finding.category,
                        severity=finding.severity.value,
                        description=finding.description,
                        fix_guidance=finding.recommendation or "",
                        source="audit",
                        tags=[finding.category, report.project_type],
                    )
                    session.add(vuln)
            await session.commit()
        logger.info(f"Ingested report {report.audit_id} into knowledge base")

    async def get_rule(self, rule_id: Optional[str]) -> Optional[Dict]:
        if not rule_id:
            return None
        return {"id": rule_id, "is_active": True}
