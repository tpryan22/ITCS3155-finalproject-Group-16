from sqlalchemy import Column, Enum, ForeignKey, Integer, String, DECIMAL, DATETIME, func
from sqlalchemy.orm import relationship

from api.models.enums import OrderStatus, OrderType
from ..dependencies.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tracking_number = Column(String(20), nullable=False, unique=True)
    customer_name = Column(String(100), nullable=False)
    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=True
    )
    email = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=False)
    address = Column(String(255), nullable=True)
    order_status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.pending)
    order_type = Column(Enum(OrderType), nullable = False)
    total = Column(DECIMAL(10,2), nullable=False, default = 0.00)
    promo_code_id = Column(Integer, ForeignKey("promo_codes.id"), nullable=True)
    # Amount taken off by the promo code; total is already after the discount.
    discount_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    
    order_date = Column(DATETIME, nullable=False, server_default=func.now())
    special_instructions = Column(String(300))

    # Line items belong to the order and are deleted with it.
    order_details = relationship(
        "OrderDetail", back_populates="order", cascade="all, delete-orphan"
    )
    customer = relationship(
        "Customer",
        back_populates="orders"
    )

    promo_code = relationship("PromoCode")

    payment = relationship(
        "Payment",
        back_populates="order",
        uselist=False
    )