import asyncio
from pathlib import Path

import asyncpg
import pytest

from backend.core.models.db_helper import engine


def test_p03():
    asyncio.run(check_design())


async def check_design():
    try:
        await check_relations()
    finally:
        await engine.dispose()


async def check_relations():
    async with engine.connect() as conn:
        raw = await conn.get_raw_connection()
        db = raw.driver_connection
        assert await db.fetchval("SELECT current_database()") == "zoo_test"
        tx = db.transaction()
        await tx.start()
        try:
            await db.execute(Path(__file__).with_name("p03.sql").read_text(encoding="utf-8"))
            rows = await db.fetch("""
                SELECT t.id, t.ration_id, t.enclosure, to_char(t.planned_time,'HH24:MI'),
                       t.keeper_id, c.performer_id, t.composition
                FROM task t LEFT JOIN completion c ON c.task_id=t.id ORDER BY t.id
            """)
            assert [row[:6] for row in rows] == [
                (6, 3, "В-2", "11:00", 1, 1), (7, 3, "В-2", "15:00", 1, None)
            ]
            assert [[(i["feed_id"], i["quantity"]) for i in row[6]]
                    for row in rows] == [[(1, 10), (2, 1)]] * 2
            with pytest.raises(asyncpg.UniqueViolationError):
                await db.execute("INSERT INTO completion SELECT * FROM completion")
        finally:
            await tx.rollback()
