from . import (
    orders,
    order_details,
    categories,
    ingredients,
    menu_items,
    recipes,
    customers,
    saved_payment_methods,
    payments,
    promo_codes,
    reviews,
    reports
)


def load_routes(app):
    app.include_router(orders.router)
    app.include_router(order_details.router)
    app.include_router(categories.router)
    app.include_router(ingredients.router)
    app.include_router(menu_items.router)
    app.include_router(recipes.router)
    app.include_router(customers.router)
    app.include_router(saved_payment_methods.router)
    app.include_router(payments.router)
    app.include_router(promo_codes.router)
    app.include_router(reviews.router)
    app.include_router(reports.router)
