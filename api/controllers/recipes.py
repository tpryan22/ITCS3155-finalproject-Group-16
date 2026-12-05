from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models import recipes as model
from ..models import menu_items, ingredients


def validate_references(db: Session, menu_item_id: int, ingredient_id: int):
    menu_item = db.query(menu_items.MenuItem).filter(
        menu_items.MenuItem.id == menu_item_id
    ).first()

    if not menu_item:
        raise HTTPException(
            status_code=404,
            detail="Menu item not found"
        )

    ingredient = db.query(ingredients.Ingredient).filter(
        ingredients.Ingredient.id == ingredient_id
    ).first()

    if not ingredient:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found"
        )


def create(db: Session, request):
    validate_references(
        db,
        request.menu_item_id,
        request.ingredient_id
    )

    new_item = model.Recipe(
        menu_item_id=request.menu_item_id,
        ingredient_id=request.ingredient_id,
        quantity_required=request.quantity_required
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Recipe already exists or conflicts with existing data"
        )

    return new_item


def read_all(db: Session):
    return db.query(model.Recipe).all()


def read_one(db: Session, item_id: int):
    item = db.query(model.Recipe).filter(
        model.Recipe.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    return item


def update(db: Session, item_id: int, request):
    item = read_one(db, item_id)

    update_data = request.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        if value is None:
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )

    validate_references(
        db,
        update_data.get("menu_item_id", item.menu_item_id),
        update_data.get("ingredient_id", item.ingredient_id)
    )

    for key, value in update_data.items():
        setattr(item, key, value)

    try:
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Recipe update conflicts with existing data"
        )

    return item


def delete(db: Session, item_id: int):
    item = read_one(db, item_id)

    try:
        db.delete(item)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Recipe cannot be deleted"
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
