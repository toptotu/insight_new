import asyncio
import json
import logging
from typing import List, Dict
from app.scanner.scanners.base import BaseScanner
from app.models.domain.audit import Finding, CodeChunk, AuditContext, Severity, CodeLocation

logger = logging.getLogger(__name__)

AGENT_PROMPTS = {
    "attacker": """You are a security researcher thinking like an attacker. Find exploitable vulnerabilities in this code.
Focus on: reentrancy, privilege escalation, fund drainage, unauthorized access.

Code ({language}):
```
{code}
```

Return JSON array of findings with: title, category, severity (critical/high/medium/low/informational), confidence (0-1), line, description, recommendation.
Return ONLY valid JSON array.""",

    "defender": """You are a defensive security auditor. Find missing security controls and protections in this code.
Focus on: missing access controls, lack of input validation, absent error handling, missing events/logs.

Code ({language}):
```
{code}
```

Return JSON array of findings with: title, category, severity (critical/high/medium/low/informational), confidence (0-1), line, description, recommendation.
Return ONLY valid JSON array.""",

    "logic": """You are a business logic security expert. Find logical flaws and design issues in this code.
Focus on: incorrect calculations, wrong state transitions, race conditions, economic attacks.

Code ({language}):
```
{code}
```

Return JSON array of findings with: title, category, severity (critical/high/medium/low/informational), confidence (0-1), line, description, recommendation.
Return ONLY valid JSON array.""",
}


class MultiAgentScanner(BaseScanner):
    scanner_type = "multi_agent"

    def __init__(self, llm=None):
        self.llm = llm

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        if not self.llm:
            logger.warning("LLM not configured, skipping multi-agent scanner")
            return []

        all_findings: List[Finding] = []
        for chunk in chunks[:5]:  # limit chunks
            agent_tasks = [
                self._agent_scan(role, prompt, chunk, context)
                for role, prompt in AGENT_PROMPTS.items()
            ]
            results = await asyncio.gather(*agent_tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, list):
                    all_findings.extend(result)
        return all_findings

    async def _agent_scan(
        self, role: str, prompt_template: str, chunk: CodeChunk, context: AuditContext
    ) -> List[Finding]:
        try:
            prompt = prompt_template.format(
                language=chunk.language,
                code=chunk.content[:3000],
            )
            response = await self.llm.ainvoke(prompt)
            text = response.content if hasattr(response, "content") else str(response)
            text = text.strip()
            if text.startswith("```"):
                parts = text.split("```")
                text = parts[1] if len(parts) > 1 else text
                if text.startswith("json"):
                    text = text[4:]
            if text.endswith("```"):
                text = text[:-3]

            raw_findings = json.loads(text.strip())
            findings = []
            for rf in (raw_findings if isinstance(raw_findings, list) else []):
                if not isinstance(rf, dict):
                    continue
                findings.append(Finding(
                    audit_id=context.audit_id,
                    title=rf.get("title", "Unknown Issue"),
                    category=rf.get("category", "unknown"),
                    severity=Severity(rf.get("severity", "medium")),
                    confidence=float(rf.get("confidence", 0.5)),
                    location=CodeLocation(
                        file=chunk.file_path,
                        line=rf.get("line", chunk.start_line),
                    ),
                    description=rf.get("description", ""),
                    recommendation=rf.get("recommendation", ""),
                    sources=[f"multi_agent_{role}"],
                ))
            return findings
        except Exception as e:
            logger.error(f"Agent {role} scan error: {e}")
            return []
