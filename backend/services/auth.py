import secrets

from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool

from backend.core.models.models import Session
from backend.core.utils.password import passwords
from backend.repositories.employee import by_login
from backend.repositories.session import revoke, token_hash
from backend.schemas.employee import Login


async def login(db, data: Login, previous: str | None):
    employee = await by_login(db, data.login)
    if not employee or not await run_in_threadpool(passwords.verify, data.password, employee.password_hash):
        raise HTTPException(401, "Неверный логин или пароль")
    if previous:
        await revoke(db, previous)
    token = secrets.token_urlsafe(32)
    db.add(Session(token_hash=token_hash(token), employee_id=employee.id))
    await db.commit()
    return employee, token
