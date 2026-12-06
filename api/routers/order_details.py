from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from ..controllers import order_details as controller
from ..schemas import order_details as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Order Details"],
    prefix="/order-details"
)


@router.post(
    "/",
    response_model=schema.OrderDetail,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.OrderDetailCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.OrderDetail])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db)


@router.get("/{detail_id}", response_model=schema.OrderDetail)
def read_one(detail_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, detail_id=detail_id)


@router.put("/{detail_id}", response_model=schema.OrderDetail)
def update(
    detail_id: int,
    request: schema.OrderDetailUpdate,
    db: Session = Depends(get_db)
):
    return controller.update(
        db=db,
        detail_id=detail_id,
        request=request
    )


@router.delete(
    "/{detail_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def delete(detail_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, detail_id=detail_id)
