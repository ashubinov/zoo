from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Feed
from backend.schemas.feed import FeedIn


async def create(db: AsyncSession, data: FeedIn):
    feed = Feed(name=data.name, unit=data.unit)
    db.add(feed)
    await db.commit()
    return feed
