from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from ..controllers import categories as controller
from ..schemas import categories as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Categories"],
    prefix="/categories"
)


@router.post(
    "/",
    response_model=schema.Category,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.CategoryCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.Category])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db)


@router.get("/{item_id}", response_model=schema.Category)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.Category)
def update(
    item_id: int,
    request: schema.CategoryUpdate,
    db: Session = Depends(get_db)
):
    return controller.update(
        db=db,
        item_id=item_id,
        request=request
    )


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def delete(item_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, item_id=item_id)
