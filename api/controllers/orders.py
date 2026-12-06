import secrets
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError

from ..models import orders as model
from ..models.order_details import OrderDetail
from ..models.menu_items import MenuItem
from ..models.recipes import Recipe
from ..models.ingredients import Ingredient
from ..models.enums import OrderStatus, OrderType
from ..services.inventory import reserve_ingredients
from . import customers as customers_controller
from . import promo_codes as promo_codes_controller

# Once an order reaches one of these, its status can no longer change.
FINAL_STATUSES = {OrderStatus.completed, OrderStatus.cancelled}


def ensure_items_editable(order):
    # Once an order is paid or finished, its items and total are locked.
    if order.payment is not None:
        raise HTTPException(
            status_code=409,
            detail="Order has already been paid; its items can no longer change"
        )

    if order.order_status in FINAL_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"Order is {order.order_status.value}; its items can no longer change"
        )


def release_ingredients(db: Session, menu_item_id: int, amount: int):
    # The opposite of reserve_ingredients: put stock back when items are removed or an order is cancelled.
    recipes = db.query(Recipe).filter(Recipe.menu_item_id == menu_item_id).all()

    for recipe in recipes:
        ingredient = db.query(Ingredient).filter(Ingredient.id == recipe.ingredient_id).first()
        if ingredient is not None:
            ingredient.stock_quantity += recipe.quantity_required * amount


def generate_tracking_number(db: Session):
    # e.g. ORD-3F9A1C2B. Retry in the unlikely case the number is already taken.
    while True:
        tracking_number = f"ORD-{secrets.token_hex(4).upper()}"
        taken = db.query(model.Order).filter(
            model.Order.tracking_number == tracking_number
        ).first()
        if not taken:
            return tracking_number


def recalculate_total(order, promo=None):
    # Subtotal from the line items, then the promo discount (if any) using Josiah's calculation.
    # The percent locked in when the order was placed keeps applying, even if the code expires later.
    subtotal = sum(
        (detail.unit_price * detail.amount for detail in order.order_details),
        Decimal("0.00")
    )
    promo = promo or order.promo_code

    if promo is None:
        order.discount_amount = Decimal("0.00")
        order.total = subtotal
        return

    order.discount_amount, order.total = promo_codes_controller.calculate_discount(
        subtotal, promo.discount_percent
    )


def create(db: Session, request):
    # Guest checkout: customer_id is optional, but if it's given it must exist.
    if request.customer_id is not None:
        customers_controller.read_one(db, request.customer_id)

    # Combine repeated lines for the same dish, e.g. two separate "1 burger" lines -> one line of 2.
    quantities = {}
    for item in request.items:
        quantities[item.menu_item_id] = quantities.get(item.menu_item_id, 0) + item.amount

    # Checked before touching stock: 404 if the code doesn't exist, 400 if it's inactive or expired.
    promo = None
    if request.promo_code:
        promo = promo_codes_controller.validate(db, request.promo_code)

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
            special_instructions=request.special_instructions,
            promo_code_id=promo.id if promo else None
        )

        for menu_item_id, amount in quantities.items():
            new_order.order_details.append(
                OrderDetail(
                    menu_item_id=menu_item_id,
                    amount=amount,
                    unit_price=prices[menu_item_id]
                )
            )

        recalculate_total(new_order, promo)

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


def read_all(db: Session, start_date: date | None = None, end_date: date | None = None):
    # Staff view: every order, newest first, optionally limited to a date range (both days inclusive).
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be on or before end_date"
        )

    query = db.query(model.Order).options(
        selectinload(model.Order.order_details).selectinload(OrderDetail.menu_item)
    )

    if start_date:
        query = query.filter(model.Order.order_date >= datetime.combine(start_date, time.min))

    if end_date:
        query = query.filter(model.Order.order_date < datetime.combine(end_date + timedelta(days=1), time.min))

    return query.order_by(model.Order.order_date.desc()).all()


def track(db: Session, tracking_number: str):
    # Customer lookup by tracking number; no account needed.
    order = db.query(model.Order).filter(
        model.Order.tracking_number == tracking_number.strip().upper()
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="No order found with that tracking number"
        )

    return order


def update_status(db: Session, order_id: int, new_status: OrderStatus):
    # Staff moves an order through its lifecycle.
    order = read_one(db, order_id)

    if order.order_status in FINAL_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"Order is already {order.order_status.value} and can no longer change"
        )

    if new_status == OrderStatus.out_for_delivery and order.order_type != OrderType.delivery:
        raise HTTPException(
            status_code=409,
            detail="Only delivery orders can be out for delivery"
        )

    if new_status == OrderStatus.cancelled:
        # The food was never made, so its ingredients go back into stock.
        for detail in order.order_details:
            release_ingredients(db, detail.menu_item_id, detail.amount)

    order.order_status = new_status

    try:
        db.commit()
        db.refresh(order)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the order status."
        )

    return order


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
