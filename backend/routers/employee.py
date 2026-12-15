from fastapi import APIRouter, Depends

from backend.dependencies import DB, zootechnician
from backend.repositories.employee import employees
from backend.schemas.employee import EmployeeCreate, EmployeeEdit, EmployeeOut
from backend.services.employee import deactivate, save

router = APIRouter(prefix="/api/employees", tags=["Сотрудники"],
                   dependencies=[Depends(zootechnician)])


@router.get("", response_model=list[EmployeeOut])
async def list_employees(db: DB):
    return await employees(db)


@router.post("", response_model=EmployeeOut, status_code=201)
async def create(data: EmployeeCreate, db: DB):
    return await save(db, data)


@router.put("/{employee_id}", response_model=EmployeeOut)
async def edit(employee_id: int, data: EmployeeEdit, db: DB):
    return await save(db, data, employee_id)


@router.post("/{employee_id}/deactivate", response_model=EmployeeOut)
async def deactivate_keeper(employee_id: int, db: DB):
    return await deactivate(db, employee_id)
