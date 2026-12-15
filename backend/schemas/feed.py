from pydantic import BaseModel, ConfigDict

from backend.schemas.common import Text


class FeedIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Text
    unit: Text


class FeedOut(FeedIn):
    id: int
