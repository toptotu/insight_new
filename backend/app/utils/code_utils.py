import os
from pathlib import Path
from typing import List
from app.models.domain.audit import CodeChunk

LANGUAGE_EXTENSIONS = {
    ".sol": "solidity", ".py": "python", ".js": "javascript",
    ".ts": "typescript", ".go": "go", ".rs": "rust", ".java": "java",
    ".rb": "ruby", ".php": "php", ".cs": "csharp", ".cpp": "cpp",
    ".c": "c", ".vue": "javascript", ".jsx": "javascript", ".tsx": "typescript",
}

MAX_CHUNK_LINES = 150
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def load_code_chunks(target_path: str, max_files: int = 50) -> List[CodeChunk]:
    chunks: List[CodeChunk] = []
    if os.path.isfile(target_path):
        chunk = _file_to_chunk(target_path, target_path)
        if chunk:
            chunks.append(chunk)
        return chunks

    count = 0
    for root, dirs, files in os.walk(target_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fname in files:
            if count >= max_files:
                break
            ext = Path(fname).suffix.lower()
            if ext not in LANGUAGE_EXTENSIONS:
                continue
            fpath = os.path.join(root, fname)
            rel_path = os.path.relpath(fpath, target_path)
            chunk = _file_to_chunk(fpath, rel_path)
            if chunk:
                chunks.append(chunk)
                count += 1

    return chunks


def _file_to_chunk(abs_path: str, rel_path: str) -> CodeChunk | None:
    try:
        ext = Path(abs_path).suffix.lower()
        language = LANGUAGE_EXTENSIONS.get(ext, "unknown")
        with open(abs_path, "r", errors="ignore") as f:
            content = f.read()
        if not content.strip():
            return None
        lines = content.split("\n")
        return CodeChunk(
            file_path=rel_path,
            content=content[:8000],
            language=language,
            start_line=1,
            end_line=min(len(lines), MAX_CHUNK_LINES),
        )
    except Exception:
        return None
