import httpx
import pytest_asyncio

from backend.core.models.db_helper import engine
from backend.dependencies import connection
from backend.main import app
from sqlalchemy.ext.asyncio import AsyncSession


@pytest_asyncio.fixture
async def client():
    assert engine.url.database == "zoo_test"
    try:
        async with engine.connect() as conn:
            transaction = await conn.begin()

            async def isolated_session():
                async with AsyncSession(conn, join_transaction_mode="create_savepoint",
                                        expire_on_commit=False) as session:
                    yield session

            app.dependency_overrides[connection] = isolated_session
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="http://test") as api:
                api.conn = conn
                yield api
            await transaction.rollback()
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
