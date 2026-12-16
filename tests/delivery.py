"""F01–F03. Run inside a dedicated test app, never against the main database."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os

import httpx

DAY = "2026-12-02"
ADMIN = os.environ["ZOO_ADMIN_LOGIN"]
A, B = "demo-ivan", "demo-petrova"
COMMENT = "Кормление без замечаний"


@contextmanager
def session(login):
    with httpx.Client(base_url="http://127.0.0.1:8000/api/", trust_env=False) as api:
        database = api.get("health").raise_for_status().json()["database"]
        if database != os.environ["POSTGRES_DB"] or database not in {"zoo_test", "zoo_restore"}:
            raise RuntimeError("Нужен изолированный тестовый стенд")
        password = os.environ["ZOO_ADMIN_PASSWORD"] if login == ADMIN else "test-keeper"
        api.post("auth/login", json=dict(login=login, password=password)).raise_for_status()
        try:
            yield api
        finally:
            api.post("auth/logout").raise_for_status()
            assert api.get("auth/me").status_code == 401


def get(api, path, **params):
    return api.get(path, params=params).raise_for_status().json()


def create(api, path, **data):
    response = api.post(path, json=data)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def seed():
    if os.environ["POSTGRES_DB"] != "zoo_test":
        raise RuntimeError("Подготовка разрешена только в zoo_test")
    with session(ADMIN) as api:
        if len(get(api, "employees")) != 1 or get(api, "animals") or get(api, "feeds"):
            raise RuntimeError("Нужна новая тестовая БД с одним зоотехником")
        keepers = [create(api, "employees", login=login, full_name=name, role="keeper", password="test-keeper")
                   for login, name in [(A, "Иванов А. А."), (B, "Петрова Е. В.")]]
        hay = create(api, "feeds", name="Сено", unit="кг")
        veg = create(api, "feeds", name="Овощи", unit="кг")
        meat = create(api, "feeds", name="Мясо", unit="кг")
        plans = {}
        for species, name, enclosure, portions in [
            ("Лев", "Симба", "В-1", [(meat, 3)]),
            ("Слон", "Боня", "В-2", [(hay, 10), (veg, 1)]),
            ("Манул", "Тимофей", "В-3", [(meat, 0.4)]),
        ]:
            animal = create(api, "animals", species=species, name=name, enclosure=enclosure)
            items = [dict(feed_id=feed, quantity=qty) for feed, qty in portions]
            ration = create(api, "rations", animal_id=animal, items=items)
            plans[name] = dict(animal_id=animal, ration_id=ration)
        tasks = [create(api, "tasks", date=DAY, planned_time=when, keeper_id=keepers[keeper], **plans[name])
                 for name, when, keeper in [("Симба", "09:00", 0), ("Боня", "11:00", 0),
                                           ("Тимофей", "12:00", 1), ("Боня", "15:00", 0),
                                           ("Боня", "17:00", 1)]]
    with session(A) as api:
        assert api.post(f"tasks/{tasks[2]}/complete").status_code == 403
        api.post(f"tasks/{tasks[1]}/complete", json={"comment": COMMENT}).raise_for_status()
    with session(B) as api:
        api.post(f"tasks/{tasks[4]}/complete", json={}).raise_for_status()


def verify():
    with session(ADMIN) as api:
        staff = get(api, "employees")
        assert len(staff) == 3 and {e["login"] for e in staff} == {ADMIN, A, B}
        animals = get(api, "animals")
        feeds = get(api, "feeds")
        assert len(animals) == len(feeds) == 3
        rations = [get(api, "rations", animal_id=a["id"]) for a in animals]
        assert all(len(items) == 1 for items in rations)
        rows = get(api, "tasks", date=DAY)
        assert [r["planned_time"] for r in rows] == ["09:00", "11:00", "12:00", "15:00", "17:00"]
        done = get(api, "tasks", date=DAY, status="completed")
        assert done == [rows[1], rows[4]]
        assert rows[1]["composition"] == rows[4]["composition"]
        assert [(i["name"], i["quantity"], i["unit"]) for i in rows[1]["composition"]] == [
            ("Сено", 10, "кг"), ("Овощи", 1, "кг")]
        path = f"animals/{rows[1]['animal_id']}/history"
        facts = get(api, path)
        assert len(facts) == 2 and {f["task_id"] for f in facts} == {r["id"] for r in done}
        payload = {key: rows[1][key] for key in ["date", "planned_time", "animal_id", "keeper_id", "ration_id"]}
        assert api.put(f"tasks/{rows[1]['id']}", json=dict(payload, planned_time="10:00")).status_code == 409
    for login, indices, comment in [(A, [0, 1, 3], COMMENT), (B, [2, 4], None)]:
        with session(login) as api:
            assert get(api, "my/tasks", date=DAY) == [rows[i] for i in indices]
            assert api.get("tasks", params={"date": DAY}).status_code == 403
            mine = get(api, path)
            assert len(mine) == 1 and mine[0] in facts and mine[0]["comment"] == comment
            assert mine[0]["performer_id"] == get(api, "auth/me")["id"]
            assert api.post(f"tasks/{mine[0]['task_id']}/complete").status_code == 409
            assert get(api, path) == mine
    snapshot = json.dumps([staff, animals, feeds, rations, rows, facts], sort_keys=True)
    print("OK", os.environ["POSTGRES_DB"], "SHA256", sha256(snapshot.encode()).hexdigest())
    print("task_id, performer_id, completed_at:", [(f["task_id"], f["performer_id"], f["completed_at"]) for f in facts])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["seed", "verify"])
    if parser.parse_args().action == "seed":
        seed()
    verify()
