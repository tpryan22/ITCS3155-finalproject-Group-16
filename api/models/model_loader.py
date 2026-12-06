
from . import (
    categories,
    ingredients,
    menu_items,
    recipes,
    customers,
    orders,
    order_details,
    payments,
    saved_payment_methods,
    reviews,
    promo_codes
)

from ..dependencies.database import Base, engine


def index():
    Base.metadata.create_all(bind=engine)

