from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

from api.models.enums import OrderStatus, OrderType
from .order_details import OrderDetail, OrderItemCreate



class OrderBase(BaseModel):
    customer_name: str
    special_instructions: Optional[str] = None


class OrderCreate(OrderBase):
    customer_id: Optional[int] = None  
    phone: str
    email: Optional[str] = None
    order_type: OrderType
    address: Optional[str] = None
    items: list[OrderItemCreate] = Field(min_length = 1)

    @model_validator(mode="after")
    def require_address_for_delivery(self):
        if self.order_type == OrderType.delivery and not (self.address and self.address.strip()):
            raise ValueError("Address is required for delivery orders.")
        return self

    

class OrderUpdate(BaseModel):
    # Contact details only. Items, total, status and tracking number are not edited here.
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    special_instructions: Optional[str] = None


class Order(OrderBase):
    id: int
    order_date: Optional[datetime] = None
    order_details: list[OrderDetail] = []
    tracking_number: str
    customer_id: Optional[int] = None   
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    order_type: OrderType
    order_status: OrderStatus
    total: Decimal

    model_config = ConfigDict(from_attributes=True)
