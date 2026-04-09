import asyncio
import logging
from typing import List, Optional
from datetime import datetime
from app.models.domain.audit import (
    Finding, AuditContext, AuditReport, AuditSummary, Severity, ValidationStatus
)

logger = logging.getLogger(__name__)

POC_PROMPT = """You are a security researcher. Generate a minimal proof-of-concept (PoC) for this vulnerability.

Vulnerability:
- Title: {title}
- Category: {category}
- Description: {description}
- Location: {file}:{line}

Provide a brief PoC explanation and pseudocode (not full working exploit). Keep it under 200 words.
If you cannot generate a PoC, explain why briefly."""

ENHANCEMENT_PROMPT = """You are a senior security auditor. Enhance the following vulnerability finding with better description and recommendations.

Current finding:
- Title: {title}
- Category: {category}
- Severity: {severity}
- Description: {description}

Provide an enhanced JSON response:
{{
  "impact": "<business impact analysis, 1-2 sentences>",
  "enhanced_recommendation": "<specific actionable fix recommendation>"
}}
Return ONLY valid JSON."""


class Enhancer:
    def __init__(self, llm=None):
        self.llm = llm

    async def enhance(
        self, findings: List[Finding], context: AuditContext, start_time: datetime = None
    ) -> AuditReport:
        if self.llm:
            enhanced_tasks = [self._enhance_finding(f, context) for f in findings]
            enhanced = await asyncio.gather(*enhanced_tasks, return_exceptions=True)
            final_findings = [
                f if isinstance(r, Exception) else r
                for f, r in zip(findings, enhanced)
            ]
        else:
            final_findings = findings

        # Only keep confirmed/likely/uncertain - not false positives
        valid_findings = [
            f for f in final_findings
            if f.validation_status not in (ValidationStatus.FALSE_POSITIVE,)
        ]

        duration = (datetime.utcnow() - start_time).total_seconds() if start_time else 0.0

        summary = self._build_summary(valid_findings)
        return AuditReport(
            audit_id=context.audit_id,
            target=context.target_path,
            project_type=context.project_type.value,
            scan_duration_seconds=duration,
            summary=summary,
            findings=valid_findings,
            generated_at=datetime.utcnow(),
        )

    async def _enhance_finding(self, finding: Finding, context: AuditContext) -> Finding:
        try:
            prompt = ENHANCEMENT_PROMPT.format(
                title=finding.title,
                category=finding.category,
                severity=finding.severity.value,
                description=finding.description[:500],
            )
            response = await self.llm.ainvoke(prompt)
            text = response.content if hasattr(response, "content") else str(response)
            text = text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            if text.endswith("```"):
                text = text[:-3]

            import json
            data = json.loads(text.strip())
            enhanced = finding.model_copy()
            enhanced.impact = data.get("impact", finding.impact)
            if data.get("enhanced_recommendation"):
                enhanced.recommendation = data["enhanced_recommendation"]
            return enhanced
        except Exception as e:
            logger.error(f"Enhancement error: {e}")
            return finding

    def _build_summary(self, findings: List[Finding]) -> AuditSummary:
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
        for f in findings:
            counts[f.severity.value] = counts.get(f.severity.value, 0) + 1
        return AuditSummary(
            total_findings=len(findings),
            critical=counts["critical"],
            high=counts["high"],
            medium=counts["medium"],
            low=counts["low"],
            informational=counts["informational"],
        )
