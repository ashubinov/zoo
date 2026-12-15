import os

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    URL.create("postgresql+asyncpg", username="zoo", password=os.environ["POSTGRES_PASSWORD"],
               host="db", database="zoo_test"),
    pool_pre_ping=True,
    connect_args={"timeout": 5},
)
