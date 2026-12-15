
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict, field_validator


class SalesRecord(BaseModel):

    # Model configuration
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    # Sales fields
    order_id: str = Field(min_length=1, max_length=50)

    order_date: date

    sku: str = Field(min_length=1, max_length=50)

    product: str = Field(min_length=1, max_length=150)

    region: str = Field(min_length=1, max_length=100)

    quantity: int = Field(gt=0)

    unit_price: Decimal = Field(gt=0)

    # Custom validation for important text fields
    @field_validator("order_id", "sku", "product", "region")
    @classmethod
    def validate_text_fields(cls, value: str) -> str:

        if not value:
            raise ValueError("This field cannot be empty")

        return value
