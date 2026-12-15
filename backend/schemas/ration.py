from pydantic import BaseModel, ConfigDict, Field


class IngredientData(BaseModel):
    model_config = ConfigDict(extra="forbid")
    feed_id: int = Field(strict=True, gt=0, le=2147483647)
    quantity: float = Field(strict=True, gt=0, allow_inf_nan=False)


class RationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    animal_id: int = Field(strict=True, gt=0, le=2147483647)
    items: list[IngredientData] = Field(min_length=1)


class RationOut(RationIn):
    id: int
