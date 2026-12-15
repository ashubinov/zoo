from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Animal, Ingredient, Ration
from backend.repositories.ration import existing_feeds, for_animal
from backend.schemas.ration import RationIn


async def check_animal(db: AsyncSession, animal_id: int):
    if not await db.get(Animal, animal_id):
        raise HTTPException(404, {"field": "animal_id", "message": "Животное не найдено"})


async def list_rations(db: AsyncSession, animal_id: int):
    await check_animal(db, animal_id)
    return await for_animal(db, animal_id)


async def save(db: AsyncSession, data: RationIn, ration_id: int | None = None):
    await check_animal(db, data.animal_id)
    feeds = await existing_feeds(db, {item.feed_id for item in data.items})
    for index, item in enumerate(data.items):
        if item.feed_id not in feeds:
            raise HTTPException(404, {
                "field": f"items[{index}].feed_id", "message": "Корм не найден",
            })

    if ration_id is None:
        ration = Ration(animal_id=data.animal_id)
        db.add(ration)
    else:
        ration = await db.get(Ration, ration_id, with_for_update=True)
        if not ration or ration.animal_id != data.animal_id:
            raise HTTPException(404, "Рацион этого животного не найден")

    ration.items = [
        Ingredient(feed_id=item.feed_id, quantity=Decimal(str(item.quantity)))
        for item in data.items
    ]
    await db.commit()
    return ration
