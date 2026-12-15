from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Feed, Ration


async def for_animal(db: AsyncSession, animal_id: int):
    query = select(Ration).where(Ration.animal_id == animal_id).order_by(Ration.id)
    return (await db.scalars(query)).all()


async def existing_feeds(db: AsyncSession, ids: set[int]):
    return set(await db.scalars(select(Feed.id).where(Feed.id.in_(ids))))
