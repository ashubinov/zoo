import os

import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio
animal = {"species": "Слон", "name": "Боня", "enclosure": "В-2"}
feed = {"name": "Сено", "unit": "кг"}


async def login(client):
    result = await client.post("/api/auth/login", json={
        "login": os.environ["ZOO_ADMIN_LOGIN"], "password": os.environ["ZOO_ADMIN_PASSWORD"],
    })
    assert result.status_code == 200


async def invalid_fields(method, path, data):
    for field in data:
        for value in [None, "", "   "]:
            invalid = data.copy()
            if value is None:
                del invalid[field]
            else:
                invalid[field] = value
            response = await method(path, json=invalid)
            assert response.status_code == 422
            assert response.json()["field"] == field


async def test_b01_animal(client):
    await login(client)
    before = (await client.get("/api/animals")).json()
    await invalid_fields(client.post, "/api/animals", animal)
    created = await client.post("/api/animals", json=animal)
    assert created.status_code == 201
    animal_id = created.json()["id"]
    assert created.json() == dict(animal, id=animal_id)
    path = f"/api/animals/{animal_id}"
    changed = dict(animal, enclosure=" В-3 ")
    response = await client.put(path, json=changed)
    expected = dict(animal, id=animal_id, enclosure="В-3")
    assert response.status_code == 200 and response.json() == expected
    await invalid_fields(client.put, path, animal)
    assert (await client.put("/api/animals/-1", json=animal)).status_code == 404
    await client.post("/api/auth/logout")
    await login(client)
    assert (await client.get("/api/animals")).json() == before + [expected]


async def test_b01_b02_reject_nul_before_database_write(client):
    await login(client)
    for path, data, field in [("/api/animals", animal, "name"), ("/api/feeds", feed, "unit")]:
        before = (await client.get(path)).json()
        response = await client.post(path, json={**data, field: "а\x00б"})
        assert response.status_code == 422
        assert response.json() == {"field": field, "message": "Удалите нулевой символ из поля"}
        assert (await client.get(path)).json() == before


async def test_b02_feed(client):
    await login(client)
    before = (await client.get("/api/feeds")).json()
    created = await client.post("/api/feeds", json=feed)
    assert created.status_code == 201
    assert created.json() == dict(feed, id=created.json()["id"])
    await invalid_fields(client.post, "/api/feeds", feed)
    await client.post("/api/auth/logout")
    await login(client)
    assert (await client.get("/api/feeds")).json() == before + [created.json()]


async def test_b03_permissions(client):
    async def denied(code, animal_id):
        assert (await client.post("/api/animals", json=animal)).status_code == code
        assert (await client.put(f"/api/animals/{animal_id}", json=dict(animal, name="Другое"))).status_code == code
        assert (await client.get("/api/feeds")).status_code == code
        assert (await client.post("/api/feeds", json=feed)).status_code == code

    assert (await client.get("/api/animals")).status_code == 401
    await denied(401, 1)
    await login(client)
    row = (await client.post("/api/animals", json=animal)).json()
    animals = (await client.get("/api/animals")).json()
    feeds = (await client.get("/api/feeds")).json()
    credentials = {"login": "test-b03", "password": "test-password"}
    await client.post("/api/employees", json=dict(credentials, full_name="Иванов", role="keeper"))
    assert (await client.post("/api/auth/login", json=credentials)).status_code == 200
    assert (await client.get("/api/animals")).json() == animals
    await denied(403, row["id"])
    await login(client)
    assert (await client.get("/api/animals")).json() == animals
    assert (await client.get("/api/feeds")).json() == feeds


async def test_b01_b02_rollback(client, monkeypatch):
    await login(client)
    row = (await client.post("/api/animals", json=animal)).json()
    animals = (await client.get("/api/animals")).json()
    feeds = (await client.get("/api/feeds")).json()

    async def fail(session):
        await session.flush()
        raise OperationalError("test", {}, Exception())

    monkeypatch.setattr(AsyncSession, "commit", fail)
    edit = await client.put(f"/api/animals/{row['id']}", json=dict(animal, enclosure="В-9"))
    assert edit.status_code == 500
    assert (await client.post("/api/animals", json=animal)).status_code == 500
    assert (await client.post("/api/feeds", json=feed)).status_code == 500
    assert (await client.get("/api/animals")).json() == animals
    assert (await client.get("/api/feeds")).json() == feeds
