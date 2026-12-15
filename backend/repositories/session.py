from hashlib import sha256

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Employee, Session


def token_hash(token: str):
    return sha256(token.encode()).hexdigest()


async def owner(db: AsyncSession, token: str):
    return await db.scalar(
        select(Employee).join(Session).where(Session.token_hash == token_hash(token), Employee.is_active)
    )


async def revoke(db: AsyncSession, token: str):
    await db.execute(delete(Session).where(Session.token_hash == token_hash(token)))


async def revoke_all(db: AsyncSession, employee_id: int):
    await db.execute(delete(Session).where(Session.employee_id == employee_id))
