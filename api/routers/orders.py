from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from ..controllers import orders as controller
from ..schemas import orders as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Orders"],
    prefix="/orders"
)


@router.post(
    "/",
    response_model=schema.Order,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.OrderCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.Order])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db)


@router.get("/{order_id}", response_model=schema.Order)
def read_one(order_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, order_id=order_id)


@router.put("/{order_id}", response_model=schema.Order)
def update(
    order_id: int,
    request: schema.OrderUpdate,
    db: Session = Depends(get_db)
):
    return controller.update(
        db=db,
        order_id=order_id,
        request=request
    )


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def delete(order_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, order_id=order_id)
