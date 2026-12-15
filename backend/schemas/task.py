import datetime as dt
import re
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def check_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("YYYY-MM-DD")
    return dt.date.fromisoformat(value)


Day = Annotated[dt.date, BeforeValidator(check_date)]
TaskId = Annotated[int, Field(gt=0, le=2147483647)]
Status = Literal["pending", "overdue", "completed"]


class MyDay(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: Day


class TaskFilters(MyDay):
    animal_id: TaskId | None = None
    keeper_id: TaskId | None = None
    status: Status | None = None
    sort: Literal["datetime", "animal", "keeper"] = "datetime"


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    date: Day
    planned_time: str = Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    animal_id: TaskId
    ration_id: TaskId
    keeper_id: TaskId


class Portion(BaseModel):
    feed_id: int
    name: str
    quantity: float
    unit: str


class TaskOut(BaseModel):
    id: int
    date: dt.date
    planned_time: str
    animal_id: int
    animal_name: str
    species: str
    enclosure: str
    ration_id: int
    composition: list[Portion]
    keeper_id: int
    keeper_name: str
    status: Status
    comment: str | None = None


class CompletionIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    comment: str | None = Field(default=None, pattern=r"^[^\x00]*$")


class CompletionOut(BaseModel):
    task_id: int
    completed_at: dt.datetime
    performer_id: int
    comment: str | None
    status: Literal["completed"] = "completed"


class HistoryItem(BaseModel):
    task_id: int
    completed_at: dt.datetime
    performer_id: int
    full_name: str
    comment: str | None
    ration_id: int
    composition: list[Portion]
