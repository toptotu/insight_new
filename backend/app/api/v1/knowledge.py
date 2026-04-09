from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.dependencies import get_knowledge_base

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class VulnCreate(BaseModel):
    title: str
    category: str = "unknown"
    severity: str = "medium"
    description: str = ""
    code_pattern: str = ""
    fix_guidance: str = ""
    tags: list = []


@router.get("/vulnerabilities")
async def list_vulnerabilities(
    skip: int = 0, limit: int = 50, category: Optional[str] = None
):
    kb = await get_knowledge_base()
    return await kb.list_vulnerabilities(skip=skip, limit=limit, category=category)


@router.post("/vulnerabilities")
async def add_vulnerability(vuln: VulnCreate):
    kb = await get_knowledge_base()
    vuln_id = await kb.add_vulnerability(vuln.model_dump())
    return {"id": vuln_id, "message": "Vulnerability added successfully"}


@router.get("/search")
async def semantic_search(q: str, top_k: int = 5):
    kb = await get_knowledge_base()
    results = await kb.search_similar_vulnerabilities(q, top_k=top_k)
    return {"results": results, "query": q}


@router.get("/checklists/{project_type}")
async def get_checklist(project_type: str):
    kb = await get_knowledge_base()
    items = await kb.get_checklist(project_type)
    return {"project_type": project_type, "items": items}
