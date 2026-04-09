from abc import ABC, abstractmethod
from typing import List
from app.models.domain.audit import Finding, CodeChunk, AuditContext


class BaseScanner(ABC):
    scanner_type: str = "base"

    @abstractmethod
    async def scan(self, chunks: List[CodeChunk], context: AuditContext) -> List[Finding]:
        ...

    async def health_check(self) -> bool:
        return True
