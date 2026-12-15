from fastapi import APIRouter, Depends, Path, Query

from backend.dependencies import DB, zootechnician
from backend.schemas.ration import RationIn, RationOut
from backend.services import ration

router = APIRouter(prefix="/api/rations", tags=["Рационы"], dependencies=[Depends(zootechnician)])


@router.get("", response_model=list[RationOut])
async def list_rations(db: DB, animal_id: int = Query(gt=0, le=2147483647)):
    return await ration.list_rations(db, animal_id)


@router.post("", response_model=RationOut, status_code=201)
async def create(data: RationIn, db: DB):
    return await ration.save(db, data)


@router.put("/{ration_id}", response_model=RationOut)
async def edit(data: RationIn, db: DB, ration_id: int = Path(gt=0, le=2147483647)):
    return await ration.save(db, data, ration_id)
