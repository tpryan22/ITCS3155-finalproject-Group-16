import secrets
from decimal import Decimal

from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError

from ..models import orders as model
from ..models.order_details import OrderDetail
from ..models.menu_items import MenuItem
from ..models.enums import OrderType
from ..services.inventory import reserve_ingredients
from . import customers as customers_controller


def generate_tracking_number(db: Session):
    # e.g. ORD-3F9A1C2B. Retry in the unlikely case the number is already taken.
    while True:
        tracking_number = f"ORD-{secrets.token_hex(4).upper()}"
        taken = db.query(model.Order).filter(
            model.Order.tracking_number == tracking_number
        ).first()
        if not taken:
            return tracking_number


def recalculate_total(order):
    order.total = sum(
        (detail.unit_price * detail.amount for detail in order.order_details),
        Decimal("0.00")
    )


def create(db: Session, request):
    # Guest checkout: customer_id is optional, but if it's given it must exist.
    if request.customer_id is not None:
        customers_controller.read_one(db, request.customer_id)

    # Combine repeated lines for the same dish, e.g. two separate "1 burger" lines -> one line of 2.
    quantities = {}
    for item in request.items:
        quantities[item.menu_item_id] = quantities.get(item.menu_item_id, 0) + item.amount

    try:
        # Checks every dish exists, is active and has enough ingredients, then deducts stock.
        # Nothing is committed yet, so a failure anywhere below undoes the deduction too.
        reserve_ingredients(db, quantities.items())

        menu_items = db.query(MenuItem).filter(
            MenuItem.id.in_(quantities.keys())
        ).all()
        prices = {item.id: item.price for item in menu_items}

        new_order = model.Order(
            tracking_number=generate_tracking_number(db),
            customer_id=request.customer_id,
            customer_name=request.customer_name,
            phone=request.phone,
            email=request.email,
            order_type=request.order_type,
            address=request.address,
            special_instructions=request.special_instructions
        )

        for menu_item_id, amount in quantities.items():
            new_order.order_details.append(
                OrderDetail(
                    menu_item_id=menu_item_id,
                    amount=amount,
                    unit_price=prices[menu_item_id]
                )
            )

        recalculate_total(new_order)

        db.add(new_order)
        db.commit()
        db.refresh(new_order)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Order conflicts with existing data"
        )

    return new_order


def read_all(db: Session):
    return db.query(model.Order).options(
        selectinload(model.Order.order_details).selectinload(OrderDetail.menu_item)
    ).order_by(model.Order.order_date.desc()).all()


def read_one(db: Session, order_id: int):
    order = db.query(model.Order).filter(
        model.Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


def update(db: Session, order_id: int, request):
    order = read_one(db, order_id)

    update_data = request.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        if value is None and key in ("customer_name", "phone"):
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )
        setattr(order, key, value)

    if order.order_type == OrderType.delivery and not (order.address and order.address.strip()):
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail="Address is required for delivery orders."
        )

    try:
        db.commit()
        db.refresh(order)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the order."
        )

    return order


def delete(db: Session, order_id: int):
    order = read_one(db, order_id)

    # A paid order is a financial record, so its payment has to be removed first.
    if order.payment is not None:
        raise HTTPException(
            status_code=409,
            detail="Order has a payment and cannot be deleted"
        )

    try:
        # Its order_details are deleted with it (cascade on Order.order_details).
        db.delete(order)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while deleting the order."
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
