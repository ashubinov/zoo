import os

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.models.models import Employee, Session
from backend.core.utils.password import passwords

pytestmark = pytest.mark.asyncio
admin = {"login": os.environ["ZOO_ADMIN_LOGIN"], "password": os.environ["ZOO_ADMIN_PASSWORD"]}
keeper = {"full_name": "Иванов Иван", "login": "keeper-test", "role": "keeper"}
credentials = {"login": keeper["login"], "password": " пароль "}
new = {**keeper, **credentials}
url = "/api/employees"


async def login(client, data=admin):
    result = await client.post("/api/auth/login", json=data)
    assert result.status_code == 200
    assert set(result.json()) == {"id", "login", "role", "full_name", "is_active"}
    assert "HttpOnly" in result.headers["set-cookie"]
    return result.json()


async def test_a01(client):
    for changes, code in [({"login": " "}, 422), ({"password": ""}, 422),
                          ({"password": "wrong"}, 401), ({"login": "unknown"}, 401)]:
        result = await client.post("/api/auth/login", json={**admin, **changes})
        assert result.status_code == code
        assert not client.cookies
    assert (await login(client))["role"] == "zootechnician"
    assert (await client.post(url, json=new)).status_code == 201
    assert (await login(client, credentials))["role"] == "keeper"


async def test_a02(client):
    await login(client)
    token = client.cookies["zoo_session"]
    for _ in range(2):
        assert (await client.post("/api/auth/logout")).status_code == 204
        assert not client.cookies
    assert (await client.get("/api/auth/me", headers={"cookie": f"zoo_session={token}"})).status_code == 401


async def test_a03(client):
    async def forbidden(code):
        assert (await client.get(url)).status_code == code
        assert (await client.post(url, json=new)).status_code == code
        assert (await client.put(url + "/1", json=keeper)).status_code == code
        assert (await client.post(url + "/1/deactivate")).status_code == code

    await forbidden(401)
    await login(client)
    await client.post(url, json=new)
    await login(client, credentials)
    await forbidden(403)
    assert (await client.get("/api/auth/me")).json()["role"] == "keeper"


async def test_a04(client):
    await login(client)
    created = (await client.post(url, json=new)).json()
    assert created == dict(keeper, id=created["id"], is_active=True)
    changed = dict(full_name="Петрова Анна", login="anna", role="zootechnician")
    result = await client.put(f"{url}/{created['id']}", json=changed)
    assert result.json() == dict(changed, id=created["id"], is_active=True)
    await client.post("/api/auth/logout")
    assert await login(client, dict(credentials, login="anna")) == result.json()
    assert (await client.get(url)).json().count(result.json()) == 1


async def test_a05(client):
    await login(client)
    created = (await client.post(url, json=new)).json()
    path = f"{url}/{created['id']}"
    assert (await client.put(path, json=keeper)).status_code == 200
    for method, target, payload in [(client.post, url, new), (client.put, path, keeper)]:
        duplicate = await method(target, json=dict(payload, login=admin["login"]))
        assert duplicate.status_code == 409 and duplicate.json()["field"] == "login"
        for field in payload:
            for value in ["  ", None]:
                data = dict(payload)
                if value is None:
                    del data[field]
                else:
                    data[field] = value
                result = await method(target, json=data)
                assert result.status_code == 422 and result.json()["field"] == field
        assert (await method(target, json=dict(payload, role="other"))).status_code == 422
    assert (await client.put(path, json=new)).status_code == 422
    assert (await client.put(url + "/999999", json=keeper)).status_code == 404
    stored = await client.conn.scalar(select(Employee.password_hash).where(Employee.login == keeper["login"]))
    assert stored.startswith("$argon2") and passwords.verify(credentials["password"], stored)
    assert (await client.get(url)).json().count(created) == 1


async def test_a05_failed_write(client, monkeypatch):
    await login(client)

    async def fail(session):
        await session.flush()
        raise OperationalError("test", {}, Exception())

    monkeypatch.setattr(AsyncSession, "commit", fail)
    assert (await client.post(url, json=new)).status_code == 500
    assert not await client.conn.scalar(select(Employee.id).where(Employee.login == keeper["login"]))


async def test_a06_protected_zootechnicians(client):
    me = await login(client)
    other = (await client.post(url, json=dict(new, role="zootechnician"))).json()
    for row in [me, other]:
        path = f"{url}/{row['id']}"
        assert (await client.put(path, json=keeper)).status_code == 403
        assert (await client.post(path + "/deactivate")).status_code == 403
        assert row in (await client.get(url)).json()


async def test_a07_deactivate(client):
    await login(client)
    created = (await client.post(url, json=new)).json()
    path = f"{url}/{created['id']}"
    tokens = []
    for _ in range(2):
        client.cookies.clear()
        await login(client, credentials)
        tokens.append(client.cookies["zoo_session"])
    assert (await client.post(path + "/deactivate")).status_code == 403

    client.cookies.clear()
    await login(client)
    result = await client.post(path + "/deactivate")
    assert result.json() == dict(created, is_active=False)
    assert result.json() in (await client.get(url)).json()
    assert (await client.post(path + "/deactivate")).status_code == 409
    assert (await client.post(url + "/999999/deactivate")).status_code == 404
    assert (await client.put(path, json=keeper)).status_code == 409
    assert (await client.put(path, json=dict(keeper, is_active=True))).status_code == 422
    assert not await client.conn.scalar(select(Session.token_hash).where(Session.employee_id == created["id"]))
    client.cookies.clear()
    for token in tokens:
        response = await client.get("/api/auth/me", headers={"cookie": f"zoo_session={token}"})
        assert response.status_code == 401
    assert (await client.post("/api/auth/login", json=credentials)).status_code == 401
