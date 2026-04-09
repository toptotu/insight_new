from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.feedback.benchmark.engine import BenchmarkEngine

router = APIRouter(prefix="/benchmark", tags=["benchmark"])


def get_benchmark_engine(db: AsyncSession = Depends(get_db)) -> BenchmarkEngine:
    from app.db import AsyncSessionLocal
    return BenchmarkEngine(session_factory=AsyncSessionLocal)


@router.get("/metrics/trend")
async def get_trend(days: int = 30, engine: BenchmarkEngine = Depends(get_benchmark_engine)):
    return await engine.get_trend(days=days)


@router.get("/reports")
async def list_reports(days: int = 30, engine: BenchmarkEngine = Depends(get_benchmark_engine)):
    return await engine.get_trend(days=days)
