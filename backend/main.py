from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from backend.core.models.db_helper import engine
from backend.dependencies import connection


@asynccontextmanager
async def lifespan(app):
    yield
    await engine.dispose()


app = FastAPI(title="График кормления", lifespan=lifespan)


@app.get("/api/health")
async def health(conn: AsyncConnection = Depends(connection)):
    database = await conn.scalar(text("SELECT current_database()"))
    return {"database": database}


app.mount("/", StaticFiles(directory=Path(__file__).parents[1] / "frontend/dist", html=True))
