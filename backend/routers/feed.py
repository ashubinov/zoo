from fastapi import APIRouter, Depends

from backend.dependencies import DB, zootechnician
from backend.repositories.feed import feeds
from backend.schemas.feed import FeedIn, FeedOut
from backend.services import feed

router = APIRouter(prefix="/api/feeds", tags=["Корма"], dependencies=[Depends(zootechnician)])


@router.get("", response_model=list[FeedOut])
async def list_feeds(db: DB):
    return await feeds(db)


@router.post("", response_model=FeedOut, status_code=201)
async def create(data: FeedIn, db: DB):
    return await feed.create(db, data)
