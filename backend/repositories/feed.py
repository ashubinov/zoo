from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Feed


async def feeds(db: AsyncSession):
    return (await db.scalars(select(Feed).order_by(Feed.id))).all()
