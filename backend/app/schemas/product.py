from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.category import CategoryOut


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category_id: int
    brand: str | None
    quantity: Decimal
    unit: str
    normalized_quantity: Decimal | None
    normalized_unit: str | None
    is_active: bool
    description: str | None


class ProductDetailOut(ProductOut):
    category: CategoryOut
