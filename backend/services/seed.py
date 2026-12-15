import asyncio
import os

from sqlalchemy import select

from backend.core.models.db_helper import engine, session_factory
from backend.core.models.models import Employee
from backend.schemas.employee import EmployeeCreate
from backend.services.employee import save


async def seed():
    async with session_factory() as db:
        if await db.scalar(select(Employee.id).limit(1)) is None:
            password = os.getenv("ZOO_ADMIN_PASSWORD", "")
            if not password.strip():
                raise RuntimeError("Укажите ZOO_ADMIN_PASSWORD в .env")
            await save(db, EmployeeCreate(
                full_name="Зоотехник", login=os.getenv("ZOO_ADMIN_LOGIN", "admin"),
                role="zootechnician", password=password,
            ))
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
