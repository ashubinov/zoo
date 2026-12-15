from fastapi import APIRouter, Depends

from backend.dependencies import DB, current_employee, zootechnician
from backend.repositories.animal import animals
from backend.schemas.animal import AnimalIn, AnimalOut
from backend.services.animal import save

router = APIRouter(prefix="/api/animals", tags=["Животные"])


@router.get("", response_model=list[AnimalOut], dependencies=[Depends(current_employee)])
async def list_animals(db: DB):
    return await animals(db)


@router.post("", response_model=AnimalOut, status_code=201, dependencies=[Depends(zootechnician)])
async def create(data: AnimalIn, db: DB):
    return await save(db, data)


@router.put("/{animal_id}", response_model=AnimalOut, dependencies=[Depends(zootechnician)])
async def edit(animal_id: int, data: AnimalIn, db: DB):
    return await save(db, data, animal_id)
