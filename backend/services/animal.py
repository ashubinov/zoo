from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Animal
from backend.schemas.animal import AnimalIn


async def save(db: AsyncSession, data: AnimalIn, animal_id: int | None = None):
    if animal_id is None:
        animal = Animal()
        db.add(animal)
    else:
        animal = await db.get(Animal, animal_id)
        if animal is None:
            raise HTTPException(404, "Животное не найдено. Выберите другую запись.")
    animal.species = data.species
    animal.name = data.name
    animal.enclosure = data.enclosure
    await db.commit()
    return animal
