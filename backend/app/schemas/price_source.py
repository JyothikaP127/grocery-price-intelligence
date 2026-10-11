from pydantic import BaseModel, ConfigDict

from app.models.price_source import SourceType


class PriceSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source_type: SourceType
    website_url: str | None
    description: str | None
    is_active: bool
