from fastapi import HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..models import reviews as model
from ..models.menu_items import MenuItem
from ..models.customers import Customer


def create(db: Session, request):
    menu_item = db.query(MenuItem).filter(
        MenuItem.id == request.menu_item_id
    ).first()

    if not menu_item:
        raise HTTPException(
            status_code=404,
            detail="Menu item not found"
        )

    if request.customer_id is not None:
        customer = db.query(Customer).filter(
            Customer.id == request.customer_id
        ).first()

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

    new_item = model.Review(
        menu_item_id=request.menu_item_id,
        customer_id=request.customer_id,
        customer_name=request.customer_name,
        rating=request.rating,
        comment=request.comment
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Review conflicts with existing data"
        )

    return new_item


def read_all(db: Session, menu_item_id: int | None = None):
    query = db.query(model.Review)

    if menu_item_id is not None:
        query = query.filter(model.Review.menu_item_id == menu_item_id)

    return query.all()


def read_one(db: Session, item_id: int):
    item = db.query(model.Review).filter(
        model.Review.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Review not found"
        )

    return item


def update(db: Session, item_id: int, request):
    item = read_one(db, item_id)

    update_data = request.model_dump(exclude_unset=True)

    if "rating" in update_data and update_data["rating"] is None:
        raise HTTPException(
            status_code=422,
            detail="rating cannot be null"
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
            detail="Review update conflicts with existing data"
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
            detail="Review is currently in use"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

def read_complaints(db: Session, max_rating: int = 2):
    return (
        db.query(model.Review)
        .filter(model.Review.rating <= max_rating)
        .order_by(model.Review.rating.asc(), model.Review.created_at.desc())
        .all()
    )