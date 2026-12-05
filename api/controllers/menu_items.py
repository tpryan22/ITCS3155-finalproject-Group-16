from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from ..models import menu_items as model
from ..models import categories
from ..models.recipes import Recipe


def create(db: Session, request):
    category = db.query(categories.Category).filter(
        categories.Category.id == request.category_id
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    new_item = model.MenuItem(
        category_id=request.category_id,
        name=request.name,
        description=request.description,
        price=request.price,
        calories=request.calories,
        is_active=request.is_active
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Menu item conflicts with existing data"
        )

    return new_item


def read_all(db: Session, category: str | None = None):
    query = db.query(model.MenuItem).options(
        selectinload(model.MenuItem.category),
        selectinload(model.MenuItem.recipes).selectinload(
            Recipe.ingredient
        )
    )

    if category is not None:
        category = category.strip()

        if not category:
            raise HTTPException(
                status_code=422,
                detail="Category cannot be empty"
            )

        query = query.join(model.MenuItem.category).filter(
            func.lower(categories.Category.name) == category.lower()
        )

    return query.all()


def read_one(db: Session, item_id: int):
    item = db.query(model.MenuItem).filter(
        model.MenuItem.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Menu item not found"
        )

    return item


def update(db: Session, item_id: int, request):
    item = read_one(db, item_id)

    update_data = request.model_dump(exclude_unset=True)

    required_fields = [
        "category_id",
        "name",
        "price",
        "is_active"
    ]

    for field in required_fields:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null"
            )

    if "category_id" in update_data:
        category = db.query(categories.Category).filter(
            categories.Category.id == update_data["category_id"]
        ).first()

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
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
            detail="Menu item update conflicts with existing data"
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
            detail="Menu item is currently in use"
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
