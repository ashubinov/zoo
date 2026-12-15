import os
from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.services import task

pytestmark = pytest.mark.asyncio
url = "/api/tasks"
day = "2026-12-02"
tomorrow = "2026-12-03"
noon = datetime(2026, 12, 2, 12, tzinfo=task.ZONE)
admin = {"login": os.environ["ZOO_ADMIN_LOGIN"], "password": os.environ["ZOO_ADMIN_PASSWORD"]}
ivan = {"login": "test-d-ivan", "password": "test-password"}


async def post(client, path, body):
    response = await client.post(path, json=body)
    assert response.status_code == 201, response.text
    return response.json()


async def read(client, **filters):
    result = await client.get(url, params={"date": day, **filters})
    assert result.status_code == 200, result.text
    return result.json()


@pytest_asyncio.fixture
async def example(client, monkeypatch):
    monkeypatch.setattr(task, "zoo_now", lambda: noon)
    me = (await client.post("/api/auth/login", json=admin)).json()
    a = await post(client, "/api/employees", dict(ivan, full_name="Иванов", role="keeper"))
    b = await post(client, "/api/employees", dict(ivan, login="test-d-b", full_name="Петрова", role="keeper"))
    items = []
    for name, quantity in [("Сено", 10), ("Овощи", 1)]:
        feed = await post(client, "/api/feeds", {"name": name, "unit": "кг"})
        items.append({"feed_id": feed["id"], "quantity": quantity})

    async def plan(species, name, enclosure, keeper, when):
        animal = await post(client, "/api/animals", dict(species=species, name=name, enclosure=enclosure))
        ration = await post(client, "/api/rations", dict(animal_id=animal["id"], items=items))
        return dict(date=day, planned_time=when, animal_id=animal["id"], ration_id=ration["id"], keeper_id=keeper)

    return {
        "bonya": await plan("Слон", "Боня", "В-2", a["id"], "11:00"),
        "simba": await plan("Лев", "Симба", "В-1", a["id"], "09:00"),
        "tim": await plan("Манул", "Тимофей", "В-3", b["id"], "12:00"),
        "admin": me["id"], "items": items,
    }


async def test_d01_reassign_reopen_snapshot(client, example):
    data = example["bonya"]
    first = await post(client, url, data)
    second = await post(client, url, dict(data, planned_time="15:00"))
    assert first["id"] != second["id"]
    assert first["enclosure"] == second["enclosure"] == "В-2"
    assert first["composition"] == second["composition"] == [
        dict(item, name=name, unit="кг") for item, name in zip(example["items"], ["Сено", "Овощи"])
    ]
    example["items"][0]["quantity"] = 12.5
    new = dict(animal_id=data["animal_id"], items=example["items"])
    assert (await client.put(f"/api/rations/{data['ration_id']}", json=new)).status_code == 200
    path = f"{url}/{second['id']}"
    changed = dict(data, keeper_id=example["tim"]["keeper_id"], planned_time="15:00")
    result = await client.put(path, json=changed)
    assert result.status_code == 200
    expected = dict(second, keeper_id=changed["keeper_id"], keeper_name="Петрова")
    assert result.json() == expected
    await client.post("/api/auth/logout")
    await client.post("/api/auth/login", json=admin)
    assert await read(client, animal_id=data["animal_id"]) == [first, expected]
    other = await post(client, "/api/rations", new)
    result = await client.put(path, json=dict(changed, ration_id=other["id"]))
    assert result.json()["composition"][0]["quantity"] == 12.5


async def test_d02_fields_references(client, example):
    data = example["bonya"]
    original = await post(client, url, data)
    path = f"{url}/{original['id']}"
    inactive = example["tim"]["keeper_id"]
    assert (await client.post(f"/api/employees/{inactive}/deactivate")).status_code == 200
    invalid = [(key, {k: v for k, v in data.items() if k != key}, 422) for key in data]
    for key, value, code in [
        ("date", "2026-02-29", 422), ("date", 0, 422), ("date", "2026-12-02T00:00", 422),
        ("planned_time", "24:00", 422), ("planned_time", "7:59", 422),
        ("planned_time", "12:60", 422), ("planned_time", "12:00:00", 422),
        ("enclosure", "Чужой", 422), ("composition", [], 422),
        ("keeper_id", example["admin"], 422), ("keeper_id", inactive, 422),
        ("keeper_id", True, 422), ("keeper_id", 2147483647, 404),
        ("animal_id", 2147483647, 404), ("ration_id", 2147483647, 404),
        ("ration_id", example["simba"]["ration_id"], 404),
    ]:
        invalid.append((key, dict(data, **{key: value}), code))
    for method, target in [(client.post, url), (client.put, path)]:
        for field, payload, code in invalid:
            response = await method(target, json=payload)
            assert response.status_code == code, response.text
            assert response.json()["field"] == field
    assert (await client.put(url + "/2147483647", json=data)).status_code == 404
    assert await read(client, animal_id=data["animal_id"]) == [original]


async def test_d02_rollback(client, example, monkeypatch):
    data = example["bonya"]
    saved = await post(client, url, data)

    async def fail(session):
        await session.flush()
        raise OperationalError("test", {}, Exception())

    monkeypatch.setattr(AsyncSession, "commit", fail)
    edit = await client.put(f"{url}/{saved['id']}", json=dict(data, planned_time="14:55"))
    assert edit.status_code == 500
    assert (await client.post(url, json=data)).status_code == 500
    assert await read(client, animal_id=data["animal_id"]) == [saved]


async def test_d03_time_and_animal(client, example):
    a = await post(client, url, dict(example["bonya"], planned_time="07:59"))
    b = await post(client, url, dict(example["tim"], planned_time="23:30"))
    assert a["status"] == "overdue" and b["status"] == "pending"
    result = await client.put(f"{url}/{a['id']}", json=dict(example["tim"], date=tomorrow))
    assert result.json() == dict(b, id=a["id"], date=tomorrow, planned_time="12:00")
    assert await read(client, animal_id=a["animal_id"]) == []
    assert await read(client, date=tomorrow, animal_id=b["animal_id"]) == [result.json()]


async def test_d04_status_boundary():
    assert task.status_at(noon, noon) == "pending"
    assert task.status_at(noon, noon + timedelta(microseconds=1)) == "overdue"
    assert task.status_at(noon, noon + timedelta(hours=1), completed=True) == "completed"


async def test_d04_filters_and_order(client, example):
    data = example["bonya"]
    late = await post(client, url, dict(data, planned_time="15:00"))
    tim = await post(client, url, example["tim"])
    simba = await post(client, url, example["simba"])
    early = await post(client, url, data)
    other = await post(client, url, dict(data, date=tomorrow))
    ids = {x["animal_id"] for x in [tim, simba, early]}

    async def rows(**filters):
        return [r for r in await read(client, **filters) if r["animal_id"] in ids]

    assert await rows(date=tomorrow) == [other]
    assert await rows() == [simba, early, tim, late]
    assert await rows(sort="animal") == [early, late, simba, tim]
    assert await rows(sort="keeper") == [simba, early, late, tim]
    assert await rows(animal_id=data["animal_id"]) == [early, late]
    assert await rows(keeper_id=data["keeper_id"]) == [simba, early, late]
    assert await rows(status="pending") == [tim, late]
    assert await rows(status="overdue") == [simba, early]
    assert await rows(status="completed") == []
    assert await rows(animal_id=data["animal_id"], keeper_id=data["keeper_id"], status="overdue") == [early]


async def test_d05_query_and_access(client, example):
    data = example["bonya"]
    saved = await post(client, url, data)
    assert await read(client, animal_id=data["animal_id"], keeper_id=example["tim"]["keeper_id"]) == []
    assert (await client.get(url)).status_code == 422
    for key in ["animal_id", "keeper_id"]:
        result = await client.get(url, params={"date": day, key: 2147483647})
        assert result.status_code == 404 and result.json()["field"] == key
    for key, value in [("date", "2026-11-31"), ("sort", "time"), ("status", "done"),
                       ("animal_id", -1), ("keeper_id", "x"), ("unknown", "a")]:
        result = await client.get(url, params={"date": day, key: value})
        assert result.status_code == 422 and result.json()["field"] == key
    await client.post("/api/auth/logout")
    for code in [401, 403]:
        if code == 403:
            assert (await client.post("/api/auth/login", json=ivan)).status_code == 200
        assert (await client.get(url, params={"date": day})).status_code == code
        assert (await client.post(url, json=data)).status_code == code
        edit = await client.put(f"{url}/{saved['id']}", json=dict(data, planned_time="14:00"))
        assert edit.status_code == code
    await client.post("/api/auth/login", json=admin)
    assert await read(client, animal_id=data["animal_id"]) == [saved]


personal = "/api/my/tasks"
petrova = dict(ivan, login="test-d-b")


async def sign_in(client, credentials):
    result = await client.post("/api/auth/login", json=credentials)
    assert result.status_code == 200
    return result.json()["id"]


def completion(row):
    return f"{url}/{row['id']}/complete"


def history(row):
    return f"/api/animals/{row['animal_id']}/history"


async def mine(client, date=day):
    response = await client.get(personal, params={"date": date})
    assert response.status_code == 200, response.text
    return response.json()


async def test_e01_personal_date_and_scope(client, example):
    late = await post(client, url, dict(example["bonya"], planned_time="15:00"))
    early = await post(client, url, example["bonya"])
    simba = await post(client, url, example["simba"])
    tim = await post(client, url, example["tim"])
    assert (await client.get(personal, params={"date": day})).status_code == 403
    await client.post("/api/auth/logout")
    assert (await client.get(personal, params={"date": day})).status_code == 401
    assert (await client.post(completion(early), json={})).status_code == 401
    assert (await client.get(history(early))).status_code == 401
    await sign_in(client, ivan)
    assert await mine(client) == [simba, early, late]
    assert await mine(client, tomorrow) == []
    for params in [{}, {"date": ""}, {"date": "2026-02-29"}, {"date": "12.02.2026"}]:
        result = await client.get(personal, params=params)
        assert result.status_code == 422 and result.json()["field"] == "date"
    forged = await client.get(personal, params={"date": day, "keeper_id": tim["keeper_id"]})
    assert forged.status_code == 422 and forged.json()["field"] == "keeper_id"
    await sign_in(client, petrova)
    assert await mine(client) == [tim]


async def test_e02_other_role_and_reassignment(client, example):
    row = await post(client, url, example["bonya"])
    for credentials in (admin, petrova):
        await sign_in(client, credentials)
        assert (await client.post(completion(row), json={"comment": "Чужой"})).status_code == 403
    await sign_in(client, ivan)
    assert await mine(client) == [row]
    old_session = client.cookies["zoo_session"]
    client.cookies.clear()
    await sign_in(client, admin)
    change = dict(example["bonya"], keeper_id=example["tim"]["keeper_id"])
    result = await client.put(f"{url}/{row['id']}", json=change)
    assert result.status_code == 200
    stale = await client.post(completion(row), json={"comment": "Старая форма"},
                              headers={"cookie": f"zoo_session={old_session}"})
    assert stale.status_code == 403
    assert (await client.get(history(row))).json() == []
    await sign_in(client, petrova)
    assert await mine(client) == [result.json()]
    assert (await client.post("/api/tasks/2147483647/complete")).status_code == 404


async def test_e03_e04_server_fact_and_repeat(client, example):
    first = await post(client, url, example["bonya"])
    second = await post(client, url, dict(example["bonya"], planned_time="15:00"))
    performer = await sign_in(client, ivan)
    for field, value in [("performer_id", example["admin"]), ("completed_at", "2020-01-01T10:00:00Z"),
                         ("keeper_id", 1), ("comment", 1), ("comment", "bad\x00text")]:
        response = await client.post(completion(first), json={field: value})
        assert response.status_code == 422 and response.json()["field"] == field
    result = await client.post(completion(first), json={"comment": "  Без замечаний  "})
    assert result.status_code == 200
    assert result.json() == dict(task_id=first["id"], status="completed", performer_id=performer,
                                 completed_at=noon.isoformat(), comment="Без замечаний")
    repeated = await client.post(completion(first), json={"comment": "Подмена"})
    assert repeated.status_code == 409 and repeated.json()["message"] == "Кормление уже выполнено"
    empty = await client.post(completion(second))
    assert empty.status_code == 200 and empty.json()["comment"] is None
    await client.post("/api/auth/logout")
    await sign_in(client, ivan)
    assert await mine(client) == [dict(first, status="completed", comment="Без замечаний"),
                                  dict(second, status="completed")]
    assert len((await client.get(history(first))).json()) == 2


async def test_e03_failed_write(client, example, monkeypatch):
    row = await post(client, url, example["bonya"])
    await sign_in(client, ivan)

    async def fail(session):
        await session.flush()
        raise OperationalError("test", {}, Exception())

    monkeypatch.setattr(AsyncSession, "commit", fail)
    assert (await client.post(completion(row), json={"comment": "Тест"})).status_code == 500
    assert await mine(client) == [row]
    assert (await client.get(history(row))).json() == []


async def test_e05_status_and_filters(client, example, monkeypatch):
    early = await post(client, url, example["bonya"])
    late = await post(client, url, dict(example["bonya"], planned_time="15:00"))
    simba = await post(client, url, example["simba"])
    tim = await post(client, url, example["tim"])
    await sign_in(client, ivan)
    monkeypatch.setattr(task, "zoo_now", lambda: noon.replace(hour=9, minute=5))
    assert (await client.post(completion(simba), json={"comment": "Кормление без замечаний"})).status_code == 200
    monkeypatch.setattr(task, "zoo_now", lambda: noon)
    assert [row["status"] for row in await mine(client)] == ["completed", "overdue", "pending"]
    await sign_in(client, petrova)
    assert await mine(client) == [tim] and tim["status"] == "pending"
    await sign_in(client, admin)
    filters = dict(animal_id=early["animal_id"], keeper_id=early["keeper_id"])
    assert await read(client, **filters, status="overdue") == [early]
    assert await read(client, **filters, status="pending") == [late]
    await sign_in(client, ivan)
    assert (await client.post(completion(early), json={})).status_code == 200
    assert (await mine(client))[1]["status"] == "completed"
    await sign_in(client, admin)
    assert await read(client, **filters, status="overdue") == []
    assert await read(client, **filters, status="completed") == [dict(early, status="completed")]


async def test_e06_e07_history_and_immutable_assignment(client, example):
    data = example["bonya"]
    a = await post(client, url, data)
    b = await post(client, url, dict(data, planned_time="15:00", keeper_id=example["tim"]["keeper_id"]))
    await post(client, url, dict(data, planned_time="17:00"))
    path = history(a)
    for row, credentials, text in [(a, ivan, "Первое"), (b, petrova, "Второе")]:
        await sign_in(client, credentials)
        assert (await client.get(path)).json() == []
        assert (await client.post(completion(row), json={"comment": text})).status_code == 200

    await sign_in(client, admin)
    assert (await client.get(history(example["simba"]))).json() == []
    assert (await client.get("/api/animals/2147483647/history")).status_code == 404
    assert (await client.get("/api/animals/0/history")).status_code == 422
    example["items"][0]["quantity"] = 99
    new = dict(animal_id=data["animal_id"], items=example["items"])
    assert (await client.put(f"/api/rations/{data['ration_id']}", json=new)).status_code == 200
    edit = dict(data, date=tomorrow, keeper_id=b["keeper_id"])
    assert (await client.put(f"{url}/{a['id']}", json=edit)).status_code == 409
    expected = [
        dict(task_id=row["id"], performer_id=row["keeper_id"], full_name=row["keeper_name"],
             completed_at=noon.isoformat(), comment=text, ration_id=row["ration_id"], composition=row["composition"])
        for row, text in [(b, "Второе"), (a, "Первое")]
    ]
    assert (await client.get(path)).json() == expected
    await sign_in(client, ivan)
    assert (await client.post(completion(a), json={})).status_code == 409
    assert (await client.get(path)).json() == expected[1:]
    await sign_in(client, petrova)
    assert (await client.get(path)).json() == expected[:1]
