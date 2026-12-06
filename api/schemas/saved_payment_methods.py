from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

# Only the last four digits are ever stored, never the full card number.
LAST_FOUR = r"^\d{4}$"
# Expiration as MM/YY, e.g. 08/28.
EXPIRATION = r"^(0[1-9]|1[0-2])/\d{2}$"


class SavedPaymentMethodBase(BaseModel):
    card_brand: str = Field(min_length=1, max_length=50)
    card_last_four: str = Field(pattern=LAST_FOUR)
    expiration: str = Field(pattern=EXPIRATION)
    is_default: bool = False

class SavedPaymentMethodCreate(SavedPaymentMethodBase):
    customer_id: int

class SavedPaymentMethod(SavedPaymentMethodBase):
    id: int
    customer_id: int
    model_config = ConfigDict(from_attributes=True)


class SavedPaymentMethodUpdate(BaseModel):
    card_brand: Optional[str] = Field(default=None, min_length=1, max_length=50)
    card_last_four: Optional[str] = Field(default=None, pattern=LAST_FOUR)
    expiration: Optional[str] = Field(default=None, pattern=EXPIRATION)
    is_default: Optional[bool] = None
