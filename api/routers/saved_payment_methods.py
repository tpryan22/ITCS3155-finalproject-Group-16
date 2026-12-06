from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from ..controllers import saved_payment_methods as controller
from ..schemas import saved_payment_methods as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Saved Payment Methods"],
    prefix="/saved-payment-methods"
)


@router.post(
    "/",
    response_model=schema.SavedPaymentMethod,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.SavedPaymentMethodCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.SavedPaymentMethod])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db)


@router.get("/{payment_method_id}", response_model=schema.SavedPaymentMethod)
def read_one(payment_method_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, payment_method_id=payment_method_id)


@router.put("/{payment_method_id}", response_model=schema.SavedPaymentMethod)
def update(
    payment_method_id: int,
    request: schema.SavedPaymentMethodUpdate,
    db: Session = Depends(get_db)
):
    return controller.update(
        db=db,
        payment_method_id=payment_method_id,
        request=request
    )


@router.delete(
    "/{payment_method_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def delete(payment_method_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, payment_method_id=payment_method_id)
