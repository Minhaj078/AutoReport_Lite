
from datetime import date
from pydantic import BaseModel, Field, model_validator


class KPIFilters(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    region: str | None = Field(default=None, min_length=1, max_length=100)
    top_n: int = Field(default=5, ge=1, le=100)

    @model_validator(mode="after")
    def validate_date_range(self):
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError("start_date cannot be after end_date")

        return self
