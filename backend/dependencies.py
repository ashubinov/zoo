from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.db_helper import session_factory
from backend.core.models.models import Employee
from backend.repositories.session import owner


async def connection(response: Response):
    response.headers["Cache-Control"] = "no-store"
    async with session_factory() as db:
        yield db


DB = Annotated[AsyncSession, Depends(connection)]
Token = Annotated[str | None, Cookie(alias="zoo_session")]


async def current_employee(db: DB, token: Token = None):
    employee = await owner(db, token) if token else None
    if not employee:
        raise HTTPException(401, "Войдите в систему")
    return employee


async def zootechnician(employee: Employee = Depends(current_employee)):
    if employee.role != "zootechnician":
        raise HTTPException(403, "Недостаточно прав")


async def keeper(employee: Employee = Depends(current_employee)):
    if employee.role != "keeper":
        raise HTTPException(403, "Недостаточно прав")
    return employee
