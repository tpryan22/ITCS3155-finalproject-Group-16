from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.orders import Order
from ..models.payments import Payment
from ..models.enums import OrderStatus, PaymentStatus


def daily_revenue(db: Session, day: date, paid_only: bool = False):
    # The whole day: midnight up to (but not including) midnight the next day.
    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)

    query = db.query(
        func.count(Order.id),
        func.coalesce(func.sum(Order.total), 0),
        func.coalesce(func.sum(Order.discount_amount), 0)
    ).filter(
        Order.order_date >= start,
        Order.order_date < end,
        Order.order_status != OrderStatus.cancelled
    )

    if paid_only:
        query = query.join(Payment, Payment.order_id == Order.id).filter(
            Payment.status == PaymentStatus.paid
        )

    order_count, revenue, discounts = query.one()

    return {
        "date": day,
        "order_count": order_count,
        "total_revenue": Decimal(str(revenue)).quantize(Decimal("0.01")),
        "total_discounts": Decimal(str(discounts)).quantize(Decimal("0.01")),
        "paid_only": paid_only,
    }