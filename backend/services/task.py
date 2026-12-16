from datetime import datetime, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Animal, Completion, Employee, Task
from backend.repositories import task as repository
from backend.schemas.task import CompletionOut, HistoryItem, Status, TaskFilters, TaskIn, TaskOut
from backend.services.ration import check_animal

ZONE = ZoneInfo("Asia/Yekaterinburg")


def zoo_now():
    return datetime.now(ZONE)


def status_at(planned: datetime, now: datetime, completed: bool = False) -> Status:
    if completed:
        return "completed"
    return "overdue" if now > planned else "pending"


def describe(task: Task, animal: Animal, keeper_name: str, now: datetime, fact: Completion | None = None):
    planned = datetime.combine(task.date, task.planned_time, ZONE)
    return TaskOut(
        id=task.id, date=task.date, planned_time=task.planned_time.isoformat(timespec="minutes"),
        animal_id=animal.id, animal_name=animal.name, species=animal.species,
        enclosure=task.enclosure, ration_id=task.ration_id, composition=task.composition,
        keeper_id=task.keeper_id, keeper_name=keeper_name,
        status=status_at(planned, now, fact is not None), comment=fact.comment if fact else None,
    )


async def schedule(db: AsyncSession, filters: TaskFilters):
    if filters.animal_id:
        await check_animal(db, filters.animal_id)
    if filters.keeper_id:
        employee = await db.get(Employee, filters.keeper_id)
        if not employee or employee.role != "keeper":
            raise HTTPException(404, {"field": "keeper_id", "message": "Смотритель не найден"})
    rows = await repository.for_day(db, filters)
    now = zoo_now()
    result = []
    for task, animal, keeper_name, fact in rows:
        item = describe(task, animal, keeper_name, now, fact)
        if not filters.status or filters.status == item.status:
            result.append(item)
    return result


async def lock_pending(db: AsyncSession, task_id: int, keeper_id: int | None = None):
    task = await db.get(Task, task_id, with_for_update=True)
    if not task:
        raise HTTPException(404, "Задание не найдено")
    if keeper_id is not None and task.keeper_id != keeper_id:
        raise HTTPException(403, "Задание вам не назначено")
    # Читаем отметку отдельным запросом после ожидания блокировки задания.
    if await db.get(Completion, task_id):
        raise HTTPException(409, "Кормление уже выполнено")
    return task


async def save(db: AsyncSession, data: TaskIn, task_id: int | None = None):
    task = Task() if task_id is None else await lock_pending(db, task_id)

    animal = await db.get(Animal, data.animal_id, with_for_update={"read": True})
    if not animal:
        raise HTTPException(404, {"field": "animal_id", "message": "Животное не найдено"})
    keeper = await db.get(Employee, data.keeper_id, with_for_update={"read": True})
    if not keeper:
        raise HTTPException(404, {"field": "keeper_id", "message": "Смотритель не найден"})
    if keeper.role != "keeper" or not keeper.is_active:
        raise HTTPException(422, {"field": "keeper_id", "message": "Выберите активного смотрителя"})

    # При переносе задания или смене смотрителя сохраняем состав на момент назначения.
    if task.ration_id != data.ration_id or task.animal_id != data.animal_id:
        if not await repository.lock_ration(db, data.ration_id, animal.id):
            raise HTTPException(404, {"field": "ration_id", "message": "Рацион этого животного не найден"})
        task.composition = await repository.composition(db, data.ration_id)
        if not task.composition:
            raise HTTPException(422, {"field": "ration_id", "message": "В рационе нет кормов"})

    task.date = data.date
    task.planned_time = time.fromisoformat(data.planned_time)
    task.animal_id = animal.id
    task.enclosure = animal.enclosure
    task.ration_id = data.ration_id
    task.keeper_id = keeper.id
    db.add(task)
    await db.commit()
    return describe(task, animal, keeper.full_name, zoo_now())


async def complete(db: AsyncSession, task_id: int, keeper_id: int, comment: str | None):
    await lock_pending(db, task_id, keeper_id)
    keeper = await db.get(Employee, keeper_id, with_for_update={"read": True}, populate_existing=True)
    if not keeper or not keeper.is_active or keeper.role != "keeper":
        raise HTTPException(403, "Недостаточно прав")
    fact = Completion(task_id=task_id, completed_at=zoo_now(), performer_id=keeper_id,
                      comment=comment or None)
    db.add(fact)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if exc.orig.sqlstate == "23505":
            raise HTTPException(409, "Кормление уже выполнено") from exc
        raise
    return CompletionOut.model_validate(fact, from_attributes=True)


async def history(db: AsyncSession, animal_id: int, employee: Employee):
    await check_animal(db, animal_id)
    rows = await repository.history(db, animal_id, employee)
    return [
        HistoryItem(task_id=fact.task_id, completed_at=fact.completed_at.astimezone(ZONE),
                    performer_id=fact.performer_id, full_name=name, comment=fact.comment,
                    ration_id=ration_id, composition=items)
        for fact, name, ration_id, items in rows
    ]
