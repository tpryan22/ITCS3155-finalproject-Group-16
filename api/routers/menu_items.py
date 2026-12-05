
from fastapi import APIRouter, Depends, Response, status, Query
from sqlalchemy.orm import Session
from ..controllers import menu_items as controller
from ..schemas import menu_items as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Menu Items"],
    prefix="/menu-items"
)


@router.post(
    "/",
    response_model=schema.MenuItem,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.MenuItemCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.MenuItemDetail])
def read_all(
    category: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    ),
    db: Session = Depends(get_db)
):
    return controller.read_all(
        db=db,
        category=category
    )


@router.get("/{item_id}", response_model=schema.MenuItemDetail)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(
        db=db,
        item_id=item_id
    )


@router.put("/{item_id}", response_model=schema.MenuItem)
def update(
    item_id: int,
    request: schema.MenuItemUpdate,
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
