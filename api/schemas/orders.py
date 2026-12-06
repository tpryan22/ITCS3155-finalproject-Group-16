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
    promo_code: Optional[str] = None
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


class OrderStatusUpdate(BaseModel):
    order_status: OrderStatus


class TrackedItem(BaseModel):
    menu_item_id: int
    amount: int

    model_config = ConfigDict(from_attributes=True)


class OrderTracking(BaseModel):
    # Public tracking view: anyone with the tracking number can see it, so no phone/email/address.
    tracking_number: str
    order_status: OrderStatus
    order_type: OrderType
    order_date: datetime
    discount_amount: Decimal = Decimal("0.00")
    total: Decimal
    order_details: list[TrackedItem] = []

    model_config = ConfigDict(from_attributes=True)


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
    promo_code_id: Optional[int] = None
    discount_amount: Decimal = Decimal("0.00")
    total: Decimal

    model_config = ConfigDict(from_attributes=True)
