from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: Text
    password: str

    @field_validator("password")
    @classmethod
    def required(cls, value):
        if not value.strip():
            raise ValueError("Заполните поле")
        return value


class EmployeeEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: Text
    login: Text
    role: Literal["zootechnician", "keeper"]


class EmployeeCreate(EmployeeEdit, Login):
    pass


class EmployeeOut(EmployeeEdit):
    id: int
    is_active: bool
