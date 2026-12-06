from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..models import promo_codes as model


def create(db: Session, request):
    new_item = model.PromoCode(
        code=request.code.strip().upper(),
        discount_percent=request.discount_percent,
        expiration_date=request.expiration_date,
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
            detail="A promo code with that code already exists"
        )

    return new_item


def read_all(db: Session):
    return db.query(model.PromoCode).all()


def read_one(db: Session, item_id: int):
    item = db.query(model.PromoCode).filter(
        model.PromoCode.id == item_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Promo code not found"
        )

    return item


def update(db: Session, item_id: int, request):
    item = read_one(db, item_id)

    update_data = request.model_dump(exclude_unset=True)

    for field in ["code", "discount_percent", "is_active"]:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null"
            )

    if "code" in update_data:
        update_data["code"] = update_data["code"].strip().upper()

    for key, value in update_data.items():
        setattr(item, key, value)

    try:
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A promo code with that code already exists"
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
            detail="Promo code is currently in use"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def validate(db: Session, code: str):
    item = db.query(model.PromoCode).filter(
        model.PromoCode.code == code.strip().upper()
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Promo code not found"
        )

    if not item.is_active:
        raise HTTPException(
            status_code=400,
            detail="Promo code is not active"
        )

    if item.expiration_date is not None and item.expiration_date < date.today():
        raise HTTPException(
            status_code=400,
            detail="Promo code has expired"
        )

    return item


def calculate_discount(total, discount_percent):
    total = Decimal(str(total))
    percent = Decimal(str(discount_percent))
    discount_amount = (total * percent / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    new_total = total - discount_amount
    return discount_amount, new_total


def apply_discount(db: Session, code: str, total):
    """Josh calls this function when creating an order."""
    if Decimal(str(total)) < 0:
        raise HTTPException(
            status_code=422,
            detail="Total cannot be negative"
        )

    promo = validate(db, code)
    discount_amount, new_total = calculate_discount(
        total, promo.discount_percent
    )

    return {
        "code": promo.code,
        "discount_percent": promo.discount_percent,
        "original_total": Decimal(str(total)),
        "discount_amount": discount_amount,
        "new_total": new_total,
    }