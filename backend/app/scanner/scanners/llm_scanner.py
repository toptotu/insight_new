import asyncio
import json
import logging
from typing import List, Optional
from app.scanner.scanners.base import BaseScanner
from app.models.domain.audit import Finding, CodeChunk, AuditContext, Severity, CodeLocation

logger = logging.getLogger(__name__)

AUDIT_PROMPT = """You are an expert security auditor. Analyze the following code for security vulnerabilities.

Code ({language}):
```
{code}
```

Return a JSON array of findings. Each finding must have:
- title: string
- category: string (e.g. reentrancy, access_control, integer_overflow, logic_error)
- severity: one of "critical", "high", "medium", "low", "informational"
- confidence: float 0.0-1.0
- line: integer (approximate line number)
- description: string (detailed explanation)
- recommendation: string (how to fix)

Return ONLY valid JSON array, no other text. If no issues found, return [].
"""


class LLMScanner(BaseScanner):
    scanner_type = "llm"

    def __init__(self, llm=None):
        self.llm = llm

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        if not self.llm:
            logger.warning("LLM not configured, skipping LLM scanner")
            return []

        all_findings: List[Finding] = []
        tasks = [self._scan_chunk(chunk, context) for chunk in chunks[:10]]  # limit chunks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, list):
                all_findings.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"LLM scan chunk error: {result}")
        return all_findings

    async def _scan_chunk(self, chunk: CodeChunk, context: AuditContext) -> List[Finding]:
        try:
            prompt = AUDIT_PROMPT.format(
                language=chunk.language,
                code=chunk.content[:4000],
            )
            response = await self.llm.ainvoke(prompt)
            text = response.content if hasattr(response, "content") else str(response)
            # Strip markdown code blocks if present
            text = text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            if text.endswith("```"):
                text = text[:-3]

            raw_findings = json.loads(text.strip())
            findings = []
            for rf in raw_findings:
                if not isinstance(rf, dict):
                    continue
                findings.append(Finding(
                    audit_id=context.audit_id,
                    title=rf.get("title", "Unknown Issue"),
                    category=rf.get("category", "unknown"),
                    severity=Severity(rf.get("severity", "medium")),
                    confidence=float(rf.get("confidence", 0.6)),
                    location=CodeLocation(
                        file=chunk.file_path,
                        line=rf.get("line", chunk.start_line),
                    ),
                    description=rf.get("description", ""),
                    recommendation=rf.get("recommendation", ""),
                    sources=["llm"],
                ))
            return findings
        except Exception as e:
            logger.error(f"LLM scan error for {chunk.file_path}: {e}")
            return []
