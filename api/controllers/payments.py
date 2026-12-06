from datetime import datetime

from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..models import payments as model
from ..models.enums import OrderStatus, PaymentMethod, PaymentStatus
from . import orders as orders_controller
from . import saved_payment_methods as saved_cards_controller


def create(db: Session, request):
    order = orders_controller.read_one(db, request.order_id)

    if order.payment is not None:
        raise HTTPException(
            status_code=409,
            detail="Order already has a payment"
        )

    if order.order_status == OrderStatus.cancelled:
        raise HTTPException(
            status_code=409,
            detail="Cannot pay for a cancelled order"
        )

    if request.amount != order.total:
        raise HTTPException(
            status_code=422,
            detail=f"Payment amount must match the order total of {order.total}"
        )

    card_last_four = request.card_last_four

    if request.saved_payment_method_id is not None:
        # Saved cards are accounts-only, and only the card's owner can use it.
        card = saved_cards_controller.read_one(db, request.saved_payment_method_id)

        if order.customer_id is None or card.customer_id != order.customer_id:
            raise HTTPException(
                status_code=403,
                detail="Saved card does not belong to this order's customer"
            )

        if request.method != PaymentMethod.card:
            raise HTTPException(
                status_code=422,
                detail="A saved card can only be used with the card payment method"
            )

        card_last_four = card.card_last_four

    if request.method == PaymentMethod.card and card_last_four is None:
        raise HTTPException(
            status_code=422,
            detail="card_last_four is required for card payments without a saved card"
        )

    if request.method == PaymentMethod.cash:
        card_last_four = None

    # Card and online payments are processed right away; cash is collected at pickup or delivery.
    paid_now = request.method != PaymentMethod.cash

    new_payment = model.Payment(
        order_id=order.id,
        saved_payment_method_id=request.saved_payment_method_id,
        method=request.method,
        status=PaymentStatus.paid if paid_now else PaymentStatus.pending,
        amount=request.amount,
        card_last_four=card_last_four,
        paid_at=datetime.now() if paid_now else None
    )

    if paid_now and order.order_status == OrderStatus.pending:
        order.order_status = OrderStatus.confirmed

    try:
        db.add(new_payment)
        db.commit()
        db.refresh(new_payment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Payment conflicts with existing data"
        )

    return new_payment


def read_all(db: Session):
    return db.query(model.Payment).all()


def read_one(db: Session, payment_id: int):
    payment = db.query(model.Payment).filter(
        model.Payment.id == payment_id
    ).first()

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    return payment


def update(db: Session, payment_id: int, request):
    # Staff updates, e.g. marking a cash payment as paid or recording a refund.
    payment = read_one(db, payment_id)

    update_data = request.model_dump(exclude_unset=True)

    if "status" in update_data and update_data["status"] is None:
        raise HTTPException(
            status_code=422,
            detail="status cannot be null"
        )

    for key, value in update_data.items():
        setattr(payment, key, value)

    if payment.status == PaymentStatus.paid and payment.paid_at is None:
        payment.paid_at = datetime.now()

    try:
        db.commit()
        db.refresh(payment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the payment."
        )

    return payment


def delete(db: Session, payment_id: int):
    payment = read_one(db, payment_id)

    try:
        db.delete(payment)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while deleting the payment."
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
