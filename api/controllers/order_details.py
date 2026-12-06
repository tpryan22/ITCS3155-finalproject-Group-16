from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..models import order_details as model
from ..models.menu_items import MenuItem
from ..models.recipes import Recipe
from ..models.ingredients import Ingredient
from ..services.inventory import reserve_ingredients
from . import orders as orders_controller


def release_ingredients(db: Session, menu_item_id: int, amount: int):
    # The opposite of reserve_ingredients: put stock back when items are removed from an order.
    recipes = db.query(Recipe).filter(Recipe.menu_item_id == menu_item_id).all()

    for recipe in recipes:
        ingredient = db.query(Ingredient).filter(Ingredient.id == recipe.ingredient_id).first()
        if ingredient is not None:
            ingredient.stock_quantity += recipe.quantity_required * amount


def create(db: Session, request):
    # Adds a dish to an existing order.
    order = orders_controller.read_one(db, request.order_id)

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
