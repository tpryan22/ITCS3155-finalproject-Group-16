from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException

from ..models.promo_codes import PromoCode
from ..controllers import orders as controller
from ..controllers import order_details as details_controller
from ..controllers import payments as payments_controller
from ..controllers import promo_codes as promo_codes_controller
from ..schemas.order_details import OrderDetailCreate
from ..schemas.payments import PaymentCreate
from .test_orders import make_db, guest_order


def add_promo(db, code, percent, expires=None, active=True):
    promo = PromoCode(code=code, discount_percent=Decimal(percent), expiration_date=expires, is_active=active)
    db.add(promo)
    db.commit()
    return promo


def test_promo_code_discounts_order_total():
    db, burger, double, patty = make_db()
    add_promo(db, "SAVE10", "10")

    order = controller.create(db, guest_order(
        [{"menu_item_id": burger.id, "amount": 2}], promo_code="save10"  # codes are case-insensitive
    ))

    assert order.promo_code_id is not None
    assert order.discount_amount == Decimal("1.70")  # 10% of 17.00
    assert order.total == Decimal("15.30")


def test_order_without_promo_has_no_discount():
    db, burger, double, patty = make_db()

    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 2}]))

    assert order.promo_code_id is None
    assert order.discount_amount == Decimal("0.00")
    assert order.total == Decimal("17.00")


@pytest.mark.parametrize("code, expected_status", [
    ("NOPE", 404),
    ("OLD", 400),
    ("OFF", 400),
])
def test_bad_promo_code_rejects_order_and_keeps_stock(code, expected_status):
    db, burger, double, patty = make_db()
    add_promo(db, "OLD", "10", expires=date.today() - timedelta(days=1))
    add_promo(db, "OFF", "10", active=False)

    with pytest.raises(HTTPException) as error:
        controller.create(db, guest_order([{"menu_item_id": double.id, "amount": 1}], promo_code=code))

    assert error.value.status_code == expected_status
    db.refresh(patty)
    assert patty.stock_quantity == Decimal("4")
    assert controller.read_all(db) == []


def test_discount_is_recalculated_when_items_are_added():
    db, burger, double, patty = make_db()
    add_promo(db, "HALF", "50")
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}], promo_code="HALF"))

    details_controller.create(db, OrderDetailCreate(order_id=order.id, menu_item_id=double.id, amount=1))

    order = controller.read_one(db, order.id)
    assert order.discount_amount == Decimal("9.75")  # 50% of 19.50
    assert order.total == Decimal("9.75")


def test_payment_must_match_discounted_total():
    db, burger, double, patty = make_db()
    add_promo(db, "SAVE10", "10")
    order = controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 2}], promo_code="SAVE10"))

    with pytest.raises(HTTPException) as error:
        payments_controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=Decimal("17.00")))
    assert error.value.status_code == 422

    payment = payments_controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=Decimal("15.30")))
    assert payment.amount == Decimal("15.30")


def test_promo_code_used_by_an_order_cannot_be_deleted():
    db, burger, double, patty = make_db()
    promo = add_promo(db, "SAVE10", "10")
    controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}], promo_code="SAVE10"))

    with pytest.raises(HTTPException) as error:
        promo_codes_controller.delete(db, promo.id)
    assert error.value.status_code == 409
