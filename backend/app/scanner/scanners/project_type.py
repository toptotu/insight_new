import asyncio
import subprocess
import json
import os
import logging
import tempfile
from typing import List
from pathlib import Path
from app.scanner.scanners.base import BaseScanner
from app.models.domain.audit import Finding, CodeChunk, AuditContext, Severity, CodeLocation, ProjectType
from app.config import settings

logger = logging.getLogger(__name__)

SEVERITY_MAP = {
    "ERROR": "high", "WARNING": "medium", "INFO": "informational",
    "HIGH": "high", "MEDIUM": "medium", "LOW": "low", "CRITICAL": "critical",
}

RULESET_MAP = {
    ProjectType.DEFI: ["defi"],
    ProjectType.NFT: ["nft"],
    ProjectType.BRIDGE: ["common"],
    ProjectType.GOVERNANCE: ["common"],
    ProjectType.GENERIC: ["common"],
}


class ProjectTypeScanner(BaseScanner):
    scanner_type = "project_type"

    def __init__(self, rules_dir: str = None):
        self.rules_dir = rules_dir or os.path.join(
            os.path.dirname(__file__), "../../../../rules"
        )

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        rule_dirs = RULESET_MAP.get(context.project_type, ["common"])
        all_findings: List[Finding] = []

        target_path = context.target_path
        if not os.path.exists(target_path):
            return []

        for rule_dir in rule_dirs:
            rule_path = os.path.join(self.rules_dir, rule_dir)
            if not os.path.exists(rule_path):
                logger.warning(f"Rule directory not found: {rule_path}")
                continue
            findings = await self._run_semgrep(target_path, rule_path, context)
            all_findings.extend(findings)

        return all_findings

    async def _run_semgrep(
        self, target_path: str, rule_path: str, context: AuditContext
    ) -> List[Finding]:
        try:
            cmd = [
                "semgrep", "scan",
                "--config", rule_path,
                "--json",
                "--no-git-ignore",
                target_path,
            ]
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    cmd, capture_output=True, text=True, timeout=60
                ),
            )
            if result.returncode not in (0, 1):
                logger.error(f"Semgrep error: {result.stderr[:500]}")
                return []

            data = json.loads(result.stdout or "{}")
            findings = []
            for r in data.get("results", []):
                extra = r.get("extra", {})
                sev_raw = extra.get("severity", "WARNING").upper()
                severity_str = SEVERITY_MAP.get(sev_raw, "medium")
                findings.append(Finding(
                    audit_id=context.audit_id,
                    title=extra.get("message", r.get("check_id", "Unknown"))[:200],
                    category=r.get("check_id", "unknown").split(".")[-1],
                    severity=Severity(severity_str),
                    confidence=0.7,
                    location=CodeLocation(
                        file=r.get("path", "unknown"),
                        line=r.get("start", {}).get("line"),
                    ),
                    description=extra.get("message", ""),
                    recommendation=extra.get("fix", "Review and fix the identified issue."),
                    rule_id=r.get("check_id"),
                    sources=["project_type"],
                ))
            return findings
        except subprocess.TimeoutExpired:
            logger.error("Semgrep timed out")
            return []
        except Exception as e:
            logger.error(f"Semgrep run error: {e}")
            return []
