import os
import logging
from typing import List
from pathlib import Path
from app.models.domain.audit import AuditTask, ScanPlan, ScannerType, ProjectType

logger = logging.getLogger(__name__)

LANGUAGE_EXTENSIONS = {
    ".sol": "solidity",
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
}

PROJECT_TYPE_HINTS = {
    "defi": ProjectType.DEFI,
    "amm": ProjectType.DEFI,
    "swap": ProjectType.DEFI,
    "lending": ProjectType.DEFI,
    "vault": ProjectType.DEFI,
    "nft": ProjectType.NFT,
    "erc721": ProjectType.NFT,
    "erc1155": ProjectType.NFT,
    "bridge": ProjectType.BRIDGE,
    "cross": ProjectType.BRIDGE,
    "governance": ProjectType.GOVERNANCE,
    "dao": ProjectType.GOVERNANCE,
    "vote": ProjectType.GOVERNANCE,
}


class Planner:
    DEFAULT_SCANNERS = [
        ScannerType.INVARIANT,
        ScannerType.PROJECT_TYPE,
    ]
    LLM_SCANNERS = [
        ScannerType.MULTI_AGENT,
        ScannerType.LLM,
        ScannerType.RAG,
    ]

    def __init__(self, has_llm: bool = False):
        self.has_llm = has_llm

    async def plan(self, task: AuditTask) -> ScanPlan:
        target = task.target_path
        project_type = task.project_type or self._detect_project_type(target)
        files, lines = self._estimate_scope(target)

        enabled = list(self.DEFAULT_SCANNERS)
        if self.has_llm:
            enabled.extend(self.LLM_SCANNERS)

        if task.enabled_scanners:
            enabled = [s for s in task.enabled_scanners if s in enabled or not self.has_llm]

        timeout = min(600, max(60, lines // 100 * 10))
        return ScanPlan(
            task_id=task.task_id,
            enabled_scanners=enabled,
            estimated_files=files,
            estimated_lines=lines,
            timeout_seconds=timeout,
            project_type=project_type,
        )

    def _detect_project_type(self, path: str) -> ProjectType:
        if not os.path.exists(path):
            return ProjectType.GENERIC
        path_lower = path.lower()
        for hint, ptype in PROJECT_TYPE_HINTS.items():
            if hint in path_lower:
                return ptype
        try:
            all_text = ""
            for root, _, files in os.walk(path):
                for fname in files[:20]:
                    fpath = os.path.join(root, fname)
                    try:
                        with open(fpath, "r", errors="ignore") as f:
                            all_text += f.read(500).lower()
                    except Exception:
                        pass
            for hint, ptype in PROJECT_TYPE_HINTS.items():
                if hint in all_text:
                    return ptype
        except Exception:
            pass
        return ProjectType.GENERIC

    def _estimate_scope(self, path: str) -> tuple:
        if not os.path.exists(path):
            if os.path.isfile(path):
                return 1, 100
            return 0, 0
        files = 0
        lines = 0
        if os.path.isfile(path):
            try:
                with open(path, "r", errors="ignore") as f:
                    return 1, len(f.readlines())
            except Exception:
                return 1, 100
        for root, _, fnames in os.walk(path):
            for fname in fnames:
                ext = Path(fname).suffix.lower()
                if ext in LANGUAGE_EXTENSIONS:
                    files += 1
                    try:
                        fpath = os.path.join(root, fname)
                        with open(fpath, "r", errors="ignore") as f:
                            lines += len(f.readlines())
                    except Exception:
                        lines += 50
        return files, lines
