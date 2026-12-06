from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class PromoCodeBase(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    discount_percent: Decimal = Field(gt=0, le=100)
    expiration_date: date | None = None
    is_active: bool = True


class PromoCodeCreate(PromoCodeBase):
    pass


class PromoCodeUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=50)
    discount_percent: Decimal | None = Field(default=None, gt=0, le=100)
    expiration_date: date | None = None
    is_active: bool | None = None


class PromoCode(PromoCodeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

class PromoCodeValidation(BaseModel):
    code: str
    discount_percent: Decimal
    expiration_date: date | None = None


class PromoCodeDiscount(BaseModel):
    code: str
    discount_percent: Decimal
    original_total: Decimal
    discount_amount: Decimal
    new_total: Decimal