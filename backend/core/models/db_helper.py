from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.core.config import database_url

engine = create_async_engine(database_url, pool_pre_ping=True, connect_args={"timeout": 5})
session_factory = async_sessionmaker(engine, expire_on_commit=False)
