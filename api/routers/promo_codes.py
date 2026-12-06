from decimal import Decimal
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from ..controllers import promo_codes as controller
from ..schemas import promo_codes as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Promo Codes"],
    prefix="/promo-codes"
)


@router.post(
    "/",
    response_model=schema.PromoCode,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.PromoCodeCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.PromoCode])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db=db)


@router.get("/validate/{code}", response_model=schema.PromoCodeValidation)
def validate(code: str, db: Session = Depends(get_db)):
    return controller.validate(db=db, code=code)


@router.get("/discount/{code}", response_model=schema.PromoCodeDiscount)
def discount(
    code: str,
    total: Decimal = Query(ge=0),
    db: Session = Depends(get_db)
):
    return controller.apply_discount(db=db, code=code, total=total)


@router.get("/{item_id}", response_model=schema.PromoCode)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.PromoCode)
def update(
    item_id: int,
    request: schema.PromoCodeUpdate,
    db: Session = Depends(get_db)
):
    return controller.update(db=db, item_id=item_id, request=request)


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def delete(item_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, item_id=item_id)