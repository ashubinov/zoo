from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Animal


async def animals(db: AsyncSession):
    return (await db.scalars(select(Animal).order_by(Animal.id))).all()
