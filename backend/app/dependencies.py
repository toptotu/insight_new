from functools import lru_cache
from app.db import AsyncSessionLocal
from app.feedback.knowledge.knowledge_base import KnowledgeBase

_kb_instance = None


async def get_knowledge_base() -> KnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase(session_factory=AsyncSessionLocal)
    return _kb_instance
