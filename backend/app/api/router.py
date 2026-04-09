from fastapi import APIRouter
from app.api.v1 import audit, knowledge, benchmark, review

api_router = APIRouter()
api_router.include_router(audit.router)
api_router.include_router(knowledge.router)
api_router.include_router(benchmark.router)
api_router.include_router(review.router)
