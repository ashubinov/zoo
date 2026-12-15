import asyncio
import secrets
from datetime import date, time

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete

from backend.core.models.db_helper import engine, session_factory
from backend.core.models.models import Animal, Completion, Employee, Ration, Session, Task
from backend.main import app
from backend.repositories.session import token_hash
from backend.services import task


@pytest_asyncio.fixture
async def assigned_task():
    # Две независимые транзакции должны видеть одни и те же исходные данные.
    assert engine.url.database == "zoo_test"
    token = secrets.token_urlsafe(32)
    try:
        async with session_factory.begin() as db:
            keeper = Employee(full_name="Тест E04", role="keeper", login=secrets.token_hex(16),
                              password_hash="disabled")
            animal = Animal(species="Слон", name="Боня", enclosure="В-2")
            db.add_all([keeper, animal])
            await db.flush()
            ration = Ration(animal_id=animal.id)
            db.add_all([ration, Session(employee_id=keeper.id, token_hash=token_hash(token))])
            await db.flush()
            row = Task(date=date(2026, 12, 2), planned_time=time(11), keeper_id=keeper.id,
                       animal_id=animal.id, enclosure=animal.enclosure, ration_id=ration.id,
                       composition=[dict(feed_id=1, name="Сено", quantity=10, unit="кг")])
            db.add(row)
            await db.flush()
        try:
            yield row, token
        finally:
            async with session_factory.begin() as db:
                await db.execute(delete(Completion).where(Completion.task_id == row.id))
                await db.execute(delete(Task).where(Task.id == row.id))
                await db.execute(delete(Ration).where(Ration.id == ration.id))
                await db.execute(delete(Animal).where(Animal.id == animal.id))
                await db.execute(delete(Session).where(Session.employee_id == keeper.id))
                await db.execute(delete(Employee).where(Employee.id == keeper.id))
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_e04_concurrent_requests(assigned_task, monkeypatch):
    row, token = assigned_task
    barrier = asyncio.Barrier(2)
    lock = task.lock_pending

    async def synchronized_lock(db, task_id, keeper_id):
        await asyncio.wait_for(barrier.wait(), timeout=5)
        return await lock(db, task_id, keeper_id)

    monkeypatch.setattr(task, "lock_pending", synchronized_lock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test",
                                 cookies={"zoo_session": token}) as api:
        path = f"/api/tasks/{row.id}/complete"
        responses = await asyncio.gather(
            api.post(path, json={"comment": "Первый"}),
            api.post(path, json={"comment": "Второй"}),
        )
        success, conflict = sorted(responses, key=lambda response: response.status_code)
        assert [success.status_code, conflict.status_code] == [200, 409]
        assert conflict.json()["message"] == "Кормление уже выполнено"
        history = (await api.get(f"/api/animals/{row.animal_id}/history")).json()
        assert len(history) == 1
        assert history[0]["task_id"] == row.id
        assert history[0]["comment"] == success.json()["comment"]
        assert history[0]["completed_at"] == success.json()["completed_at"]
