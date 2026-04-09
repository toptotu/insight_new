import logging
import re
from typing import List
from app.scanner.scanners.base import BaseScanner
from app.models.domain.audit import Finding, CodeChunk, AuditContext, Severity, CodeLocation

logger = logging.getLogger(__name__)

# Simple pattern-based invariant checks (without Z3 for simplicity)
INVARIANT_PATTERNS = [
    {
        "name": "Missing reentrancy guard",
        "pattern": r"(call|transfer|send)\s*\(",
        "language_pattern": r"\.(call|transfer|send)\s*\(",
        "category": "reentrancy",
        "severity": "high",
        "description": "External call detected without reentrancy protection. Consider adding a reentrancy guard.",
        "recommendation": "Add ReentrancyGuard modifier or follow the Checks-Effects-Interactions pattern.",
    },
    {
        "name": "Unchecked arithmetic",
        "pattern": r"\+\+|--|\+\s*=|-\s*=|\*\s*=",
        "category": "integer_overflow",
        "severity": "medium",
        "description": "Arithmetic operation without overflow check detected.",
        "recommendation": "Use SafeMath library or Solidity 0.8+ built-in overflow protection.",
    },
    {
        "name": "tx.origin usage",
        "pattern": r"tx\.origin",
        "category": "access_control",
        "severity": "high",
        "description": "Usage of tx.origin for authorization is vulnerable to phishing attacks.",
        "recommendation": "Use msg.sender instead of tx.origin for authorization.",
    },
    {
        "name": "Hardcoded address",
        "pattern": r"0x[0-9a-fA-F]{40}",
        "category": "configuration",
        "severity": "low",
        "description": "Hardcoded address detected. This reduces flexibility and may cause issues.",
        "recommendation": "Use constructor parameters or configuration variables instead of hardcoded addresses.",
    },
    {
        "name": "Suicide/selfdestruct",
        "pattern": r"\b(selfdestruct|suicide)\s*\(",
        "category": "dangerous_function",
        "severity": "high",
        "description": "selfdestruct/suicide can permanently destroy the contract.",
        "recommendation": "Ensure selfdestruct is protected by strong access controls.",
    },
    {
        "name": "Block timestamp dependency",
        "pattern": r"block\.timestamp|now\b",
        "category": "timestamp_dependency",
        "severity": "low",
        "description": "Block timestamp can be manipulated by miners within ~15 seconds.",
        "recommendation": "Avoid using block.timestamp for critical logic. Consider using block numbers.",
    },
    {
        "name": "Delegatecall usage",
        "pattern": r"\.delegatecall\s*\(",
        "category": "dangerous_function",
        "severity": "high",
        "description": "delegatecall executes code in the context of the calling contract, which is dangerous.",
        "recommendation": "Ensure delegatecall targets are trusted and validated. Avoid delegatecall to user-supplied addresses.",
    },
]


class InvariantScanner(BaseScanner):
    scanner_type = "invariant"

    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        findings: List[Finding] = []
        for chunk in chunks:
            chunk_findings = self._check_invariants(chunk, context)
            findings.extend(chunk_findings)
        return findings

    def _check_invariants(self, chunk: CodeChunk, context: AuditContext) -> List[Finding]:
        findings = []
        lines = chunk.content.split("\n")
        for pattern_def in INVARIANT_PATTERNS:
            pattern = pattern_def.get("language_pattern") or pattern_def["pattern"]
            regex = re.compile(pattern, re.IGNORECASE)
            matched_lines = []
            for i, line in enumerate(lines, start=chunk.start_line):
                if regex.search(line):
                    matched_lines.append(i)

            if matched_lines:
                findings.append(Finding(
                    audit_id=context.audit_id,
                    title=pattern_def["name"],
                    category=pattern_def["category"],
                    severity=Severity(pattern_def["severity"]),
                    confidence=0.6,
                    location=CodeLocation(
                        file=chunk.file_path,
                        line=matched_lines[0],
                    ),
                    description=f"{pattern_def['description']} (found at lines: {matched_lines[:5]})",
                    recommendation=pattern_def["recommendation"],
                    sources=["invariant"],
                ))
        return findings
