from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Animal, Completion, Employee, Feed, Ingredient, Ration, Task
from backend.schemas.task import TaskFilters


async def lock_ration(db: AsyncSession, ration_id: int, animal_id: int):
    # Правка состава берёт FOR UPDATE на той же записи рациона.
    return await db.scalar(
        select(Ration.id)
        .where(Ration.id == ration_id, Ration.animal_id == animal_id)
        .with_for_update(read=True)
    )


async def composition(db: AsyncSession, ration_id: int):
    query = (
        select(Feed.id.label("feed_id"), Feed.name, Ingredient.quantity, Feed.unit)
        .join(Ingredient, Ingredient.feed_id == Feed.id)
        .where(Ingredient.ration_id == ration_id)
        .order_by(Ingredient.id)
    )
    return [dict(row, quantity=float(row.quantity)) for row in (await db.execute(query)).mappings()]


async def for_day(db: AsyncSession, filters: TaskFilters):
    query = (
        select(Task, Animal, Employee.full_name, Completion)
        .join(Animal, Animal.id == Task.animal_id)
        .join(Employee, Employee.id == Task.keeper_id)
        .outerjoin(Completion, Completion.task_id == Task.id)
        .where(Task.date == filters.date)
    )
    if filters.animal_id:
        query = query.where(Task.animal_id == filters.animal_id)
    if filters.keeper_id:
        query = query.where(Task.keeper_id == filters.keeper_id)
    if filters.sort == "animal":
        query = query.order_by(Animal.name)
    elif filters.sort == "keeper":
        query = query.order_by(Employee.full_name)
    return await db.execute(query.order_by(Task.planned_time, Task.id))


async def history(db: AsyncSession, animal_id: int, employee: Employee):
    query = (
        select(Completion, Employee.full_name, Task.ration_id, Task.composition)
        .join(Task, Task.id == Completion.task_id)
        .join(Employee, Employee.id == Completion.performer_id)
        .where(Task.animal_id == animal_id)
        .order_by(Completion.completed_at.desc(), Completion.task_id.desc())
    )
    # Для истории важен фактический исполнитель, поэтому фильтруем по отметке.
    if employee.role != "zootechnician":
        query = query.where(Completion.performer_id == employee.id)
    return await db.execute(query)
