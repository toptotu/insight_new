import logging
import json
from typing import List, Tuple, Dict, Any, Optional
from app.models.domain.audit import Finding, AuditContext, ValidationStatus, Severity

logger = logging.getLogger(__name__)

INVALID_RULES = {
    "false_positive_patterns": [
        "test_", "_test", "mock_", "_mock", "stub_", "fixture_",
    ]
}

VALIDATION_PROMPT = """You are a security expert verifying if the following vulnerability finding is a genuine security issue.

Finding:
- Title: {title}
- Category: {category}
- Severity: {severity}
- Description: {description}
- File: {file}

Code context:
```
{code_context}
```

Respond with a JSON object:
{{
  "verdict": "confirmed" | "likely" | "uncertain" | "false_positive",
  "confidence": <float 0.0-1.0>,
  "reasoning": "<brief explanation>"
}}

Return ONLY valid JSON."""


class MultiStageValidator:
    def __init__(self, llm=None, knowledge_base=None):
        self.llm = llm
        self.kb = knowledge_base

    async def validate(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], List[Dict[str, Any]]]:
        stage_reports = []

        # Stage 1: Invalid Rules Check
        stage1_valid, stage1_filtered = self._invalid_rules_check(findings, context)
        stage_reports.append({
            "stage": "invalid_rules",
            "input": len(findings),
            "output": len(stage1_valid),
            "filtered": len(stage1_filtered),
        })

        # Stage 2: Main Validation (LLM if available)
        if self.llm:
            import asyncio
            stage2_valid, stage2_filtered = await self._main_validation(stage1_valid, context)
        else:
            stage2_valid = stage1_valid
            stage2_filtered = []
        stage_reports.append({
            "stage": "main_validation",
            "input": len(stage1_valid),
            "output": len(stage2_valid),
            "filtered": len(stage2_filtered),
        })

        # Stage 3: Missing Check
        supplementary = await self._missing_check(stage2_valid, context)
        all_findings = stage2_valid + supplementary
        stage_reports.append({
            "stage": "missing_check",
            "input": len(stage2_valid),
            "supplementary_added": len(supplementary),
            "output": len(all_findings),
        })

        # Stage 4: Intended Design Check (basic heuristic)
        stage4_valid, by_design = self._design_check(all_findings, context)
        stage_reports.append({
            "stage": "intended_design",
            "input": len(all_findings),
            "by_design": len(by_design),
            "output": len(stage4_valid),
        })

        return stage4_valid, stage_reports

    def _invalid_rules_check(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], List[Finding]]:
        valid, filtered = [], []
        for f in findings:
            file_lower = f.location.file.lower()
            is_test = any(p in file_lower for p in INVALID_RULES["false_positive_patterns"])
            if is_test and f.severity in (Severity.LOW, Severity.INFORMATIONAL):
                f.validation_status = ValidationStatus.FALSE_POSITIVE
                f.filter_reason = "test_file_low_severity"
                filtered.append(f)
            else:
                valid.append(f)
        return valid, filtered

    async def _main_validation(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], List[Finding]]:
        import asyncio
        valid, filtered = [], []
        tasks = [self._validate_finding(f, context) for f in findings]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for f, result in zip(findings, results):
            if isinstance(result, Exception):
                valid.append(f)
                continue
            verdict, confidence = result
            f.confidence = confidence
            f.validation_status = ValidationStatus(verdict)
            if verdict == "false_positive":
                filtered.append(f)
            else:
                valid.append(f)
        return valid, filtered

    async def _validate_finding(
        self, finding: Finding, context: AuditContext
    ) -> Tuple[str, float]:
        try:
            code_context = self._get_code_context(finding, context)
            prompt = VALIDATION_PROMPT.format(
                title=finding.title,
                category=finding.category,
                severity=finding.severity.value,
                description=finding.description[:500],
                file=finding.location.file,
                code_context=code_context[:1000],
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
            data = json.loads(text.strip())
            return data.get("verdict", "uncertain"), float(data.get("confidence", 0.5))
        except Exception as e:
            logger.error(f"Validation error: {e}")
            return "uncertain", finding.confidence

    def _get_code_context(self, finding: Finding, context: AuditContext) -> str:
        try:
            import os
            file_path = os.path.join(context.target_path, finding.location.file)
            if not os.path.exists(file_path):
                file_path = finding.location.file
            if not os.path.exists(file_path):
                return ""
            with open(file_path, "r", errors="ignore") as f:
                lines = f.readlines()
            target_line = (finding.location.line or 1) - 1
            start = max(0, target_line - 5)
            end = min(len(lines), target_line + 10)
            return "".join(lines[start:end])
        except Exception:
            return ""

    async def _missing_check(
        self, findings: List[Finding], context: AuditContext
    ) -> List[Finding]:
        # Basic coverage check using checklists from knowledge base
        if not self.kb:
            return []
        try:
            checklist = await self.kb.get_checklist(context.project_type.value)
            covered = {f.category for f in findings}
            missing = [item for item in checklist if item.get("category") not in covered]
            supplementary = []
            for item in missing[:3]:
                supplementary.append(Finding(
                    audit_id=context.audit_id,
                    title=f"[Coverage Gap] {item.get('item_name', 'Unknown')}",
                    category=item.get("category", "unknown"),
                    severity=Severity(item.get("severity", "informational")),
                    confidence=0.3,
                    location={"file": context.target_path, "line": None},
                    description=f"No findings detected for checklist item: {item.get('description', item.get('item_name', ''))}",
                    recommendation="Manually review this area for potential issues.",
                    sources=["missing_check"],
                    validation_status=ValidationStatus.UNCERTAIN,
                ))
            return supplementary
        except Exception as e:
            logger.error(f"Missing check error: {e}")
            return []

    def _design_check(
        self, findings: List[Finding], context: AuditContext
    ) -> Tuple[List[Finding], List[Finding]]:
        valid, by_design = [], []
        for f in findings:
            if "by_design" in f.description.lower() or "intentional" in f.description.lower():
                f.validation_status = ValidationStatus.BY_DESIGN
                f.design_rationale = "Identified as intentional design based on description"
                by_design.append(f)
            else:
                valid.append(f)
        return valid, by_design
