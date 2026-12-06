from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..models import customers as model
def create(db: Session, request):
    new_customer = model.Customer(
        name = request.name, 
        email = request.email,
        phone = request.phone,
        address = request.address
    )

    try:
        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Customer with this email already exists"
        )
    return new_customer

def read_all(db: Session):
    return db.query(model.Customer).all()

def read_one(db: Session, customer_id: int):
    customer = db.query(model.Customer).filter(
        model.Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )
    return customer

def update(db: Session, customer_id: int, request):
    customer = read_one(db, customer_id)

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is None and key != "address":
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )
        setattr(customer, key, value)
    try:
        db.commit()
        db.refresh(customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while updating the customer. Please check the data and try again."
        )

    return customer

def delete(db: Session, customer_id: int):
    customer = read_one(db, customer_id)

    try:
        db.delete(customer)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflict occurred while deleting the customer. Please check for related records and try again."
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)