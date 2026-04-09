import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy import select
from app.models.db.models import BenchmarkReportDB, FindingDB, ReviewTaskDB
from app.models.domain.audit import AuditReport

logger = logging.getLogger(__name__)

THRESHOLDS = {
    "precision": 0.80,
    "coverage_rate": 0.85,
    "consistency": 0.90,
}


class BenchmarkEngine:
    def __init__(self, session_factory):
        self._session = session_factory

    async def evaluate(self, report: AuditReport) -> Dict[str, Any]:
        findings = report.findings
        total = len(findings)
        if total == 0:
            metrics = self._empty_metrics()
        else:
            severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
            for f in findings:
                severity_counts[f.severity.value] = severity_counts.get(f.severity.value, 0) + 1
            confirmed = sum(1 for f in findings if f.validation_status.value in ("confirmed", "likely"))
            precision = confirmed / total if total > 0 else 0.0
            metrics = {
                "total_findings": total,
                "confirmed": confirmed,
                "precision": round(precision, 3),
                "coverage_rate": round(min(1.0, total / max(1, 5)), 3),
                "severity_distribution": severity_counts,
                "avg_confidence": round(sum(f.confidence for f in findings) / total, 3) if total > 0 else 0.0,
                "scan_duration_seconds": report.scan_duration_seconds,
            }

        alerts = self._check_alerts(metrics)
        report_record = BenchmarkReportDB(
            audit_id=report.audit_id,
            metrics=metrics,
            alerts=alerts,
            tp_count=metrics.get("confirmed", 0),
            fp_count=total - metrics.get("confirmed", 0),
        )
        async with self._session() as session:
            session.add(report_record)
            await session.commit()

        return {"metrics": metrics, "alerts": alerts}

    def _empty_metrics(self) -> Dict[str, Any]:
        return {
            "total_findings": 0,
            "confirmed": 0,
            "precision": 0.0,
            "coverage_rate": 0.0,
            "severity_distribution": {},
            "avg_confidence": 0.0,
            "scan_duration_seconds": 0.0,
        }

    def _check_alerts(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        alerts = []
        if metrics.get("precision", 1.0) < THRESHOLDS["precision"]:
            alerts.append({
                "metric": "precision",
                "value": metrics["precision"],
                "threshold": THRESHOLDS["precision"],
                "message": "Precision below threshold, consider expert review",
            })
        return alerts

    async def get_trend(self, days: int = 30) -> List[Dict[str, Any]]:
        async with self._session() as session:
            result = await session.execute(
                select(BenchmarkReportDB)
                .order_by(BenchmarkReportDB.created_at.desc())
                .limit(days)
            )
            reports = result.scalars().all()
            return [
                {
                    "id": str(r.id),
                    "audit_id": r.audit_id,
                    "metrics": r.metrics,
                    "alerts": r.alerts,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in reversed(reports)
            ]
