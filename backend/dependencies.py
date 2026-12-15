from backend.core.models.db_helper import engine


async def connection():
    async with engine.connect() as conn:
        yield conn
