from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from backend.core.models.models import Employee
from backend.core.utils.password import passwords
from backend.repositories.session import revoke_all
from backend.schemas.employee import EmployeeCreate, EmployeeEdit


async def get_keeper(db, employee_id: int):
    employee = await db.get(Employee, employee_id, with_for_update=True)
    if not employee:
        raise HTTPException(404, "Сотрудник не найден")
    if employee.role != "keeper":
        raise HTTPException(403, "Нельзя изменять учётную запись зоотехника")
    if not employee.is_active:
        raise HTTPException(409, "Учётная запись уже деактивирована")
    return employee


async def save(db, data: EmployeeCreate | EmployeeEdit, employee_id: int | None = None):
    if isinstance(data, EmployeeCreate):
        employee = Employee(password_hash=await run_in_threadpool(passwords.hash, data.password))
        db.add(employee)
    else:
        employee = await get_keeper(db, employee_id)
    employee.full_name = data.full_name
    employee.login = data.login
    employee.role = data.role
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if exc.orig.sqlstate == "23505":
            raise HTTPException(409, {"field": "login", "message": "Логин уже занят"}) from exc
        raise
    return employee


async def deactivate(db, employee_id: int):
    keeper = await get_keeper(db, employee_id)
    # Отключение и отзыв всех сеансов должны сохраниться одной транзакцией.
    keeper.is_active = False
    await revoke_all(db, employee_id)
    await db.commit()
    return keeper
