from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models import saved_payment_methods as model
from . import customers as customers_controller


def clear_other_defaults(db: Session, customer_id: int, keep_id: int | None = None):
    # A customer can only have one default card, so unset any others.
    query = db.query(model.SavedPaymentMethod).filter(
        model.SavedPaymentMethod.customer_id == customer_id,
        model.SavedPaymentMethod.is_default.is_(True)
    )

    if keep_id is not None:
        query = query.filter(model.SavedPaymentMethod.id != keep_id)

    for card in query.all():
        card.is_default = False


def create(db: Session, request):
    # Saved cards are accounts-only, so the customer must exist (404 if not).
    customers_controller.read_one(db, request.customer_id)

    new_card = model.SavedPaymentMethod(
        customer_id=request.customer_id,
        card_brand=request.card_brand,
        card_last_four=request.card_last_four,
        expiration=request.expiration,
        is_default=request.is_default
    )

    if new_card.is_default:
        clear_other_defaults(db, request.customer_id)

    try:
        db.add(new_card)
        db.commit()
        db.refresh(new_card)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Saved payment method conflicts with existing data"
        )

    return new_card


def read_all(db: Session):
    return db.query(model.SavedPaymentMethod).all()


def read_one(db: Session, payment_method_id: int):
    card = db.query(model.SavedPaymentMethod).filter(
        model.SavedPaymentMethod.id == payment_method_id
    ).first()

    if not card:
        raise HTTPException(
            status_code=404,
            detail="Saved payment method not found"
        )

    return card


def update(db: Session, payment_method_id: int, request):
    card = read_one(db, payment_method_id)

    update_data = request.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        # Every column on this table is NOT NULL.
        if value is None:
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )
        setattr(card, key, value)

    if update_data.get("is_default"):
        clear_other_defaults(db, card.customer_id, keep_id=card.id)

    try:
        db.commit()
        db.refresh(card)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the saved payment method."
        )

    return card


def delete(db: Session, payment_method_id: int):
    # Past payments made with this card are kept; their saved_payment_method_id is set to NULL.
    card = read_one(db, payment_method_id)

    try:
        db.delete(card)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while deleting the saved payment method."
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
