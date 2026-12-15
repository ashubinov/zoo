from fastapi import APIRouter
from sqlalchemy import func, select

from backend.dependencies import DB

router = APIRouter()


@router.get("/api/health")
async def health(db: DB):
    return {"database": await db.scalar(select(func.current_database()))}
