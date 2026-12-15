import os

from sqlalchemy import URL

database_url = URL.create(
    "postgresql+asyncpg",
    username="zoo",
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.getenv("POSTGRES_HOST", "db"),
    database=os.getenv("POSTGRES_DB", "zoo"),
)
