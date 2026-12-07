from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from ..dependencies.database import Base
from ..models import model_loader  # noqa: F401  (registers every model)
from ..models.categories import Category
from ..models.ingredients import Ingredient
from ..models.menu_items import MenuItem
from ..models.recipes import Recipe
from ..models.enums import OrderStatus
from ..controllers import orders as controller
from ..controllers import order_details as details_controller
from ..schemas.orders import OrderCreate, OrderUpdate
from ..schemas.order_details import OrderDetailCreate, OrderDetailUpdate


def make_db():
    # In-memory database with one category, two dishes and their recipes.
    engine = create_engine("sqlite://")
    if engine.dialect.name == "sqlite":
        # SQLite ignores foreign keys unless told otherwise; MySQL always enforces them.
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    db = Session(engine)

    category = Category(name="Burgers")
    bun = Ingredient(name="Bun", stock_quantity=Decimal("10"), unit="each", low_stock_threshold=Decimal("2"))
    patty = Ingredient(name="Patty", stock_quantity=Decimal("4"), unit="each", low_stock_threshold=Decimal("1"))
    db.add_all([category, bun, patty])
    db.flush()

    burger = MenuItem(category_id=category.id, name="Burger", price=Decimal("8.50"), is_active=True)
    double = MenuItem(category_id=category.id, name="Double Burger", price=Decimal("11.00"), is_active=True)
    db.add_all([burger, double])
    db.flush()

    db.add_all([
        Recipe(menu_item_id=burger.id, ingredient_id=bun.id, quantity_required=Decimal("1")),
        Recipe(menu_item_id=burger.id, ingredient_id=patty.id, quantity_required=Decimal("1")),
        Recipe(menu_item_id=double.id, ingredient_id=bun.id, quantity_required=Decimal("1")),
        Recipe(menu_item_id=double.id, ingredient_id=patty.id, quantity_required=Decimal("2")),
    ])
    db.commit()
    return db, burger, double, patty


def guest_order(items, **overrides):
    data = {
        "customer_name": "Guest",
        "phone": "555-0000",
        "order_type": "takeout",
        "items": items,
    }
    data.update(overrides)
    return OrderCreate(**data)


def test_guest_takeout_order_sets_total_prices_and_tracking():
    db, burger, double, patty = make_db()

    order = controller.create(db, guest_order([
        {"menu_item_id": burger.id, "amount": 2},
        {"menu_item_id": double.id, "amount": 1},
    ]))

    assert order.customer_id is None
    assert order.order_status == OrderStatus.pending
    assert order.tracking_number.startswith("ORD-")
    assert order.total == Decimal("28.00")  # 2 x 8.50 + 1 x 11.00
    assert {d.unit_price for d in order.order_details} == {Decimal("8.50"), Decimal("11.00")}


def test_order_deducts_ingredient_stock():
    db, burger, double, patty = make_db()

    controller.create(db, guest_order([{"menu_item_id": double.id, "amount": 1}]))

    db.refresh(patty)
    assert patty.stock_quantity == Decimal("2")  # 4 - 2


def test_out_of_stock_order_is_rejected_and_changes_nothing():
    db, burger, double, patty = make_db()

    with pytest.raises(HTTPException) as error:
        controller.create(db, guest_order([{"menu_item_id": double.id, "amount": 3}]))  # needs 6 patties

    assert error.value.status_code == 409
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("4")
    assert controller.read_all(db) == []


def test_unknown_customer_is_rejected():
    db, burger, double, patty = make_db()

    with pytest.raises(HTTPException) as error:
        controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}], customer_id=99))

    assert error.value.status_code == 404


def test_update_cannot_remove_delivery_address():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order(
        [{"menu_item_id": burger.id, "amount": 1}],
        order_type="delivery",
        address="123 Main St",
    ))

    with pytest.raises(HTTPException) as error:
        controller.update(db, order.id, OrderUpdate(address=None))

    assert error.value.status_code == 422
    assert controller.read_one(db, order.id).address == "123 Main St"


def test_changing_item_amount_updates_stock_and_total():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))
    detail = order.order_details[0]

    details_controller.update(db, detail.id, OrderDetailUpdate(amount=3))
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("1")  # 4 - 3
    assert controller.read_one(db, order.id).total == Decimal("25.50")

    details_controller.update(db, detail.id, OrderDetailUpdate(amount=1))
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("3")  # stock returned
    assert controller.read_one(db, order.id).total == Decimal("8.50")


def test_adding_and_removing_items_keeps_total_correct():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    added = details_controller.create(db, OrderDetailCreate(order_id=order.id, menu_item_id=double.id, amount=1))
    assert controller.read_one(db, order.id).total == Decimal("19.50")

    details_controller.delete(db, added.id)
    assert controller.read_one(db, order.id).total == Decimal("8.50")

    with pytest.raises(HTTPException) as error:
        details_controller.delete(db, order.order_details[0].id)  # last item
    assert error.value.status_code == 409


def test_delete_order_removes_its_details():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    controller.delete(db, order.id)

    assert controller.read_all(db) == []
    assert details_controller.read_all(db) == []


def test_track_order_by_tracking_number():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    found = controller.track(db, order.tracking_number.lower())  # lookup ignores case
    assert found.id == order.id

    with pytest.raises(HTTPException) as error:
        controller.track(db, "ORD-NOTREAL")
    assert error.value.status_code == 404


def test_staff_status_updates_and_final_statuses():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    controller.update_status(db, order.id, OrderStatus.preparing)
    controller.update_status(db, order.id, OrderStatus.completed)
    assert controller.read_one(db, order.id).order_status == OrderStatus.completed

    with pytest.raises(HTTPException) as error:
        controller.update_status(db, order.id, OrderStatus.preparing)
    assert error.value.status_code == 409


def test_takeout_order_cannot_be_out_for_delivery():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    with pytest.raises(HTTPException) as error:
        controller.update_status(db, order.id, OrderStatus.out_for_delivery)
    assert error.value.status_code == 409


def test_cancelling_order_returns_stock_and_locks_items():
    db, burger, double, patty = make_db()
    order = controller.create(db, guest_order([{"menu_item_id": double.id, "amount": 1}]))
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("2")

    controller.update_status(db, order.id, OrderStatus.cancelled)
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("4")

    with pytest.raises(HTTPException) as error:
        details_controller.update(db, order.order_details[0].id, OrderDetailUpdate(amount=2))
    assert error.value.status_code == 409


def test_filter_orders_by_date_range():
    from datetime import date, datetime, timedelta

    db, burger, double, patty = make_db()
    old = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))
    new = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}], customer_name="Other"))
    reference_date = datetime(2026, 12, 6, 12, 0, 0)
    old.order_date = reference_date - timedelta(days=10)
    new.order_date = reference_date
    db.commit()

    today = reference_date.date()
    assert [o.id for o in controller.read_all(db, start_date=today, end_date=today)] == [new.id]
    assert [o.id for o in controller.read_all(db, end_date=today - timedelta(days=5))] == [old.id]
    assert len(controller.read_all(db)) == 2

    with pytest.raises(HTTPException) as error:
        controller.read_all(db, start_date=today, end_date=today - timedelta(days=1))
    assert error.value.status_code == 422
