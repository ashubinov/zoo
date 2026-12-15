from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.core.models.models import Employee
from backend.dependencies import DB, keeper, zootechnician
from backend.schemas.task import CompletionIn, CompletionOut, MyDay, TaskFilters, TaskId, TaskIn, TaskOut
from backend.services import task

router = APIRouter(prefix="/api", tags=["График кормления"])
Keeper = Annotated[Employee, Depends(keeper)]


@router.get("/tasks", response_model=list[TaskOut], dependencies=[Depends(zootechnician)])
async def schedule(db: DB, filters: Annotated[TaskFilters, Query()]):
    return await task.schedule(db, filters)


@router.post("/tasks", response_model=TaskOut, status_code=201, dependencies=[Depends(zootechnician)])
async def create(data: TaskIn, db: DB):
    return await task.save(db, data)


@router.put("/tasks/{task_id}", response_model=TaskOut, dependencies=[Depends(zootechnician)])
async def edit(task_id: TaskId, data: TaskIn, db: DB):
    return await task.save(db, data, task_id)


@router.get("/my/tasks", response_model=list[TaskOut])
async def my_tasks(db: DB, employee: Keeper, day: Annotated[MyDay, Query()]):
    filters = TaskFilters(date=day.date.isoformat(), keeper_id=employee.id)
    return await task.schedule(db, filters)


@router.post("/tasks/{task_id}/complete", response_model=CompletionOut)
async def complete(task_id: TaskId, db: DB, employee: Keeper, data: CompletionIn = CompletionIn()):
    return await task.complete(db, task_id, employee.id, data.comment)
