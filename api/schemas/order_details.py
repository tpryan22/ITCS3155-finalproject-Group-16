
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from .menu_items import MenuItem


class OrderDetailBase(BaseModel):
    amount: int = Field(gt=0)


class OrderDetailCreate(OrderDetailBase):
    # Adds an item to an existing order; unit_price is copied from the menu by the server.
    order_id: int
    menu_item_id: int


class OrderDetailUpdate(BaseModel):
    # Only the quantity can change. Moving a line to another order or dish means delete + create.
    amount: Optional[int] = Field(default=None, gt=0)


class OrderDetail(OrderDetailBase):
    id: int
    order_id: int
    menu_item_id: int
    menu_item: Optional[MenuItem] = None
    unit_price: Decimal

    model_config = ConfigDict(from_attributes=True)

class OrderItemCreate(BaseModel):
    menu_item_id: int
    amount: int = Field(gt=0)
    