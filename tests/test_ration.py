import os

import pytest
import pytest_asyncio
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio
url = "/api/rations"


async def login(client):
    response = await client.post("/api/auth/login", json={
        "login": os.environ["ZOO_ADMIN_LOGIN"], "password": os.environ["ZOO_ADMIN_PASSWORD"],
    })
    assert response.status_code == 200


@pytest_asyncio.fixture
async def data(client):
    await login(client)
    animal = await client.post("/api/animals", json={"species": "Слон", "name": "Боня", "enclosure": "В-2"})
    items = []
    for name, quantity in [("Сено", 10), ("Овощи", 1.25)]:
        feed = await client.post("/api/feeds", json={"name": name, "unit": "кг"})
        items.append({"feed_id": feed.json()["id"], "quantity": quantity})
    return {"animal_id": animal.json()["id"], "items": items}


async def read(client, data):
    response = await client.get(url, params={"animal_id": data["animal_id"]})
    assert response.status_code == 200
    return response.json()


async def test_c01_create_edit_reopen(client, data):
    assert await read(client, data) == []
    result = await client.post(url, json=data)
    assert result.status_code == 201
    ration_id = result.json()["id"]
    assert result.json() == dict(data, id=ration_id)
    second = (await client.post(url, json=dict(data, items=data["items"][1:]))).json()
    data["items"][0]["quantity"] = 12.5
    path = f"{url}/{ration_id}"
    edited = await client.put(path, json=data)
    assert edited.json() == dict(data, id=ration_id)
    await client.post("/api/auth/logout")
    await login(client)
    assert await read(client, data) == [edited.json(), second]
    feeds = {f["id"]: f["unit"] for f in (await client.get("/api/feeds")).json()}
    assert [feeds[i["feed_id"]] for i in data["items"]] == ["кг", "кг"]
    data["items"].pop()
    assert (await client.put(path, json=data)).status_code == 200
    assert await read(client, data) == [dict(data, id=ration_id), second]


async def test_c02_required_fields(client, data):
    assert (await client.get(url)).status_code == 422
    for payload, field in [
        ({"items": data["items"]}, "animal_id"),
        ({"animal_id": data["animal_id"]}, "items"),
        (dict(data, items=[]), "items"),
        (dict(data, items=[{"quantity": 1}]), "items[0].feed_id"),
        (dict(data, items=[{"feed_id": 1}]), "items[0].quantity"),
    ]:
        result = await client.post(url, json=payload)
        assert result.status_code == 422
        assert result.json()["field"] == field
    for value in [0, -1, "много", True, None]:
        data["items"][1]["quantity"] = value
        result = await client.post(url, json=data)
        assert result.status_code == 422
        assert result.json()["field"] == "items[1].quantity"
    assert await read(client, data) == []


async def test_c02_c03_wrong_references(client, data):
    created = (await client.post(url, json=data)).json()
    path = f"{url}/{created['id']}"
    other = await client.post("/api/animals", json={"species": "Лев", "name": "Симба", "enclosure": "В-1"})
    foreign = dict(data, animal_id=other.json()["id"])
    assert (await client.put(path, json=foreign)).status_code == 404
    assert await read(client, foreign) == []
    assert (await client.post(url, json=dict(data, animal_id=2147483647))).status_code == 404
    assert (await client.put(url + "/2147483647", json=data)).status_code == 404
    data["items"][0]["quantity"] = 42
    data["items"][1]["feed_id"] = 2147483647
    for method, target in [(client.put, path), (client.post, url)]:
        result = await method(target, json=data)
        assert result.status_code == 404
        assert result.json()["field"] == "items[1].feed_id"
    assert await read(client, data) == [created]


async def test_c03_failed_transaction(client, data, monkeypatch):
    created = (await client.post(url, json=data)).json()

    async def fail(session):
        await session.flush()
        raise OperationalError("test", {}, Exception())

    monkeypatch.setattr(AsyncSession, "commit", fail)
    data["items"][1]["quantity"] = 7
    assert (await client.put(f"{url}/{created['id']}", json=data)).status_code == 500
    assert (await client.post(url, json=data)).status_code == 500
    assert await read(client, data) == [created]


async def test_c03_permissions(client, data):
    created = (await client.post(url, json=data)).json()
    keeper = {"login": "test-c03", "password": "test-password"}
    await client.post("/api/employees", json=dict(keeper, full_name="Иванов", role="keeper"))
    await client.post("/api/auth/logout")
    data["items"][0]["quantity"] = 30
    for status in (401, 403):
        if status == 403:
            assert (await client.post("/api/auth/login", json=keeper)).status_code == 200
        assert (await client.get(url, params={"animal_id": data["animal_id"]})).status_code == status
        assert (await client.post(url, json=data)).status_code == status
        assert (await client.put(f"{url}/{created['id']}", json=data)).status_code == status
    await login(client)
    assert await read(client, data) == [created]
