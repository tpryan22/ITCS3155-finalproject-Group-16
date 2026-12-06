from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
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
def read_all(
    start_date: date | None = Query(default=None, description="Only orders on or after this day (YYYY-MM-DD)"),
    end_date: date | None = Query(default=None, description="Only orders on or before this day (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    return controller.read_all(db, start_date=start_date, end_date=end_date)


@router.get("/track/{tracking_number}", response_model=schema.OrderTracking)
def track(tracking_number: str, db: Session = Depends(get_db)):
    return controller.track(db=db, tracking_number=tracking_number)


@router.patch("/{order_id}/status", response_model=schema.Order)
def update_status(
    order_id: int,
    request: schema.OrderStatusUpdate,
    db: Session = Depends(get_db)
):
    return controller.update_status(
        db=db,
        order_id=order_id,
        new_status=request.order_status
    )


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
