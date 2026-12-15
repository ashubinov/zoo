from pydantic import BaseModel, ConfigDict

from backend.schemas.common import Text


class AnimalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    species: Text
    name: Text
    enclosure: Text


class AnimalOut(AnimalIn):
    id: int
