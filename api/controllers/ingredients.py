from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models import ingredients as model


def create(db: Session, request):
    new_item = model.Ingredient(
        name=request.name,
        stock_quantity=request.stock_quantity,
        unit=request.unit,
        low_stock_threshold=request.low_stock_threshold
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Ingredient already exists"
        )

    return new_item


def read_all(db: Session):
    return db.query(model.Ingredient).all()


def read_one(db: Session, item_id: int):
    item = db.query(model.Ingredient).filter(
        model.Ingredient.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found"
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

        setattr(item, key, value)

    try:
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Ingredient update conflicts with existing data"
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
            detail="Ingredient is currently in use"
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
