import datetime as dt
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, UniqueConstraint, true
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.models.base import Base


class Employee(Base):
    __tablename__ = "employee"
    __table_args__ = (
        CheckConstraint("role IN ('zootechnician', 'keeper')", name="employee_role"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str]
    login: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]
    is_active: Mapped[bool] = mapped_column(server_default=true())


class Session(Base):
    __tablename__ = "auth_session"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"))


class Animal(Base):
    __tablename__ = "animal"

    id: Mapped[int] = mapped_column(primary_key=True)
    species: Mapped[str]
    name: Mapped[str]
    enclosure: Mapped[str]


class Feed(Base):
    __tablename__ = "feed"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    unit: Mapped[str]


class Ration(Base):
    __tablename__ = "ration"
    __table_args__ = (UniqueConstraint("id", "animal_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    animal_id: Mapped[int] = mapped_column(ForeignKey("animal.id"))
    items: Mapped[list["Ingredient"]] = relationship(
        lazy="selectin", order_by="Ingredient.id", cascade="all, delete-orphan"
    )


class Ingredient(Base):
    __tablename__ = "ingredient"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive_quantity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ration_id: Mapped[int] = mapped_column(ForeignKey("ration.id"))
    feed_id: Mapped[int] = mapped_column(ForeignKey("feed.id"))
    quantity: Mapped[Decimal]


class Task(Base):
    __tablename__ = "task"
    __table_args__ = (
        ForeignKeyConstraint(["ration_id", "animal_id"], ["ration.id", "ration.animal_id"]),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(index=True)
    planned_time: Mapped[dt.time]
    animal_id: Mapped[int]
    enclosure: Mapped[str]
    ration_id: Mapped[int]
    composition: Mapped[list[dict]] = mapped_column(JSONB)
    keeper_id: Mapped[int] = mapped_column(ForeignKey("employee.id"))


class Completion(Base):
    __tablename__ = "completion"

    task_id: Mapped[int] = mapped_column(ForeignKey("task.id"), primary_key=True)
    completed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))
    performer_id: Mapped[int] = mapped_column(ForeignKey("employee.id"))
    comment: Mapped[str | None]
