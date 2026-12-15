from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Employee


async def by_login(db: AsyncSession, login: str):
    return await db.scalar(
        select(Employee).where(Employee.login == login, Employee.is_active).with_for_update()
    )


async def employees(db: AsyncSession):
    return (await db.scalars(select(Employee).order_by(Employee.full_name, Employee.id))).all()
