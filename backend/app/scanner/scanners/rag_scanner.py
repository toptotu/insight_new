import logging
from typing import List, Optional
from app.scanner.scanners.base import BaseScanner
from app.models.domain.audit import Finding, CodeChunk, AuditContext, Severity, CodeLocation

logger = logging.getLogger(__name__)


class RAGScanner(BaseScanner):
    scanner_type = "rag"

    def __init__(self, llm=None, knowledge_base=None):
        self.llm = llm
        self.kb = knowledge_base

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        if not self.llm or not self.kb:
            logger.warning("RAG scanner requires LLM and knowledge base")
            return []

        all_findings: List[Finding] = []
        for chunk in chunks[:5]:
            findings = await self._scan_chunk(chunk, context)
            all_findings.extend(findings)
        return all_findings

    async def _scan_chunk(self, chunk: CodeChunk, context: AuditContext) -> List[Finding]:
        try:
            similar_vulns = await self.kb.search_similar_vulnerabilities(
                chunk.content[:1000], top_k=3
            )
            if not similar_vulns:
                return []

            vuln_context = "\n\n".join([
                f"Known vulnerability: {v.get('title', '')}\n"
                f"Category: {v.get('category', '')}\n"
                f"Description: {v.get('description', '')}"
                for v in similar_vulns
            ])

            import json
            prompt = f"""You are a security auditor. Based on the known vulnerability patterns below, 
analyze if the code contains similar issues.

Known vulnerability patterns:
{vuln_context}

Code to analyze ({chunk.language}):
```
{chunk.content[:2000]}
```

Return a JSON array of findings that match the known vulnerability patterns.
Each finding: title, category, severity (critical/high/medium/low/informational), confidence (0-1), line, description, recommendation.
Return ONLY valid JSON array. If no matches, return []."""

            response = await self.llm.ainvoke(prompt)
            text = response.content if hasattr(response, "content") else str(response)
            text = text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            if text.endswith("```"):
                text = text[:-3]

            raw = json.loads(text.strip())
            findings = []
            for rf in (raw if isinstance(raw, list) else []):
                if not isinstance(rf, dict):
                    continue
                findings.append(Finding(
                    audit_id=context.audit_id,
                    title=rf.get("title", "Similar Vulnerability Pattern"),
                    category=rf.get("category", "unknown"),
                    severity=Severity(rf.get("severity", "medium")),
                    confidence=float(rf.get("confidence", 0.55)),
                    location=CodeLocation(
                        file=chunk.file_path,
                        line=rf.get("line", chunk.start_line),
                    ),
                    description=rf.get("description", ""),
                    recommendation=rf.get("recommendation", ""),
                    sources=["rag"],
                ))
            return findings
        except Exception as e:
            logger.error(f"RAG scan error: {e}")
            return []
