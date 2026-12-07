from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..controllers import reports as controller
from ..schemas import reports as schema
from ..dependencies.database import get_db


router = APIRouter(
    tags=["Reports"],
    prefix="/reports"
)


@router.get("/daily-revenue", response_model=schema.DailyRevenue)
def daily_revenue(
    day: date = Query(
        alias="date",
        description="The day to report on (YYYY-MM-DD)"
    ),
    paid_only: bool = Query(
        default=False,
        description="If true, only count orders whose payment is marked paid"
    ),
    db: Session = Depends(get_db)
):
    return controller.daily_revenue(db=db, day=day, paid_only=paid_only)