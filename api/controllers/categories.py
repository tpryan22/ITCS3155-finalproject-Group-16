from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models import categories as model


def create(db: Session, request):
    new_item = model.Category(
        name=request.name
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Category already exists"
        )

    return new_item


def read_all(db: Session):
    return db.query(model.Category).all()


def read_one(db: Session, item_id: int):
    item = db.query(model.Category).filter(
        model.Category.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    return item


def update(db: Session, item_id: int, request):
    item = read_one(db, item_id)

    update_data = request.model_dump(exclude_unset=True)

    if "name" in update_data and update_data["name"] is None:
        raise HTTPException(
            status_code=422,
            detail="Category name cannot be null"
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
            detail="Category name already exists"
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
            detail="Category is currently in use"
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
