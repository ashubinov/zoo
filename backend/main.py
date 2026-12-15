from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from backend.core import exceptions
from backend.core.models.db_helper import engine
from backend.routers import animal, auth, employee, feed, health, ration, task


@asynccontextmanager
async def lifespan(app):
    yield
    await engine.dispose()


app = FastAPI(title="График кормления", lifespan=lifespan)
app.add_exception_handler(HTTPException, exceptions.http_error)
app.add_exception_handler(RequestValidationError, exceptions.invalid_input)
app.add_exception_handler(SQLAlchemyError, exceptions.database_error)
app.include_router(auth.router)
app.include_router(employee.router)
app.include_router(animal.router)
app.include_router(feed.router)
app.include_router(ration.router)
app.include_router(task.router)
app.include_router(health.router)

dist = Path(__file__).parents[1] / "frontend/dist"
app.mount("/", StaticFiles(directory=dist, html=True))
