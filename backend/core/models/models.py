from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, true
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
