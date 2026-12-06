from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..models import order_details as model
from ..models.menu_items import MenuItem
from ..services.inventory import reserve_ingredients
from . import orders as orders_controller
from .orders import release_ingredients


def create(db: Session, request):
    # Adds a dish to an existing order.
    order = orders_controller.read_one(db, request.order_id)
    orders_controller.ensure_items_editable(order)

    try:
        reserve_ingredients(db, [(request.menu_item_id, request.amount)])

        menu_item = db.query(MenuItem).filter(MenuItem.id == request.menu_item_id).first()

        new_detail = model.OrderDetail(
            menu_item_id=request.menu_item_id,
            amount=request.amount,
            unit_price=menu_item.price
        )
        order.order_details.append(new_detail)
        orders_controller.recalculate_total(order)

        db.commit()
        db.refresh(new_detail)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Order detail conflicts with existing data"
        )

    return new_detail


def read_all(db: Session):
    return db.query(model.OrderDetail).all()


def read_one(db: Session, detail_id: int):
    detail = db.query(model.OrderDetail).filter(
        model.OrderDetail.id == detail_id
    ).first()

    if not detail:
        raise HTTPException(
            status_code=404,
            detail="Order detail not found"
        )

    return detail


def update(db: Session, detail_id: int, request):
    detail = read_one(db, detail_id)
    orders_controller.ensure_items_editable(detail.order)

    update_data = request.model_dump(exclude_unset=True)

    if "amount" in update_data and update_data["amount"] is None:
        raise HTTPException(
            status_code=422,
            detail="amount cannot be null"
        )

    new_amount = update_data.get("amount", detail.amount)
    difference = new_amount - detail.amount

    try:
        if difference > 0:
            reserve_ingredients(db, [(detail.menu_item_id, difference)])
        elif difference < 0:
            release_ingredients(db, detail.menu_item_id, -difference)

        detail.amount = new_amount
        orders_controller.recalculate_total(detail.order)

        db.commit()
        db.refresh(detail)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the order detail."
        )

    return detail


def delete(db: Session, detail_id: int):
    detail = read_one(db, detail_id)
    order = detail.order
    orders_controller.ensure_items_editable(order)

    # An order must keep at least one item; delete the whole order instead.
    if len(order.order_details) <= 1:
        raise HTTPException(
            status_code=409,
            detail="Cannot remove the last item from an order. Delete the order instead."
        )

    try:
        release_ingredients(db, detail.menu_item_id, detail.amount)
        order.order_details.remove(detail)
        orders_controller.recalculate_total(order)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while deleting the order detail."
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
