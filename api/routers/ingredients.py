from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from ..controllers import ingredients as controller
from ..schemas import ingredients as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Ingredients"],
    prefix="/ingredients"
)


@router.post(
    "/",
    response_model=schema.Ingredient,
    status_code=status.HTTP_201_CREATED
)
def create(
    request: schema.IngredientCreate,
    db: Session = Depends(get_db)
):
    return controller.create(db=db, request=request)


@router.get("/", response_model=list[schema.Ingredient])
def read_all(db: Session = Depends(get_db)):
    return controller.read_all(db)


@router.get("/{item_id}", response_model=schema.Ingredient)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db=db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.Ingredient)
def update(
    item_id: int,
    request: schema.IngredientUpdate,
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
